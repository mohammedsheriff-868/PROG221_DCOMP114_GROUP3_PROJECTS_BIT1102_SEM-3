-- =====================================================================
--  Citizen Complaint System  -  PostgreSQL backend (Database Systems)
--  File 2 of 4: functions, stored procedures, triggers and views
--  Run AFTER 01_schema.sql   (psql -U postgres -d complaint_db -f 02_functions_triggers_views.sql)
-- =====================================================================

BEGIN;

-- =====================================================================
--  A. FUNCTIONS
-- =====================================================================

-- A1. Tracking ID such as CMP-20261211-A1B2C3 (same format as the Python app)
CREATE OR REPLACE FUNCTION fn_generate_tracking_id() RETURNS VARCHAR AS $$
    SELECT 'CMP-' || TO_CHAR(NOW(), 'YYYYMMDD') || '-' ||
           UPPER(SUBSTR(MD5(RANDOM()::TEXT || CLOCK_TIMESTAMP()::TEXT), 1, 6));
$$ LANGUAGE sql;

-- A2. Priority score 0-100 (same rule as compute_priority() in models.py):
--     severity * 12, +20 for urgent services, +10 otherwise, capped at 100
CREATE OR REPLACE FUNCTION fn_compute_priority(p_severity INT, p_category TEXT)
RETURNS INT AS $$
    SELECT LEAST(100,
        p_severity * 12 +
        CASE WHEN LOWER(COALESCE(p_category, '')) ~ '(water|health|security|police|electric|power)'
             THEN 20 ELSE 10 END);
$$ LANGUAGE sql IMMUTABLE;

-- A3. "get or create" helpers: return the id, inserting a new row when needed.
--     They let the existing GUI keep sending plain text (names) to the database.
CREATE OR REPLACE FUNCTION fn_get_or_create_citizen(p_name TEXT, p_phone TEXT) RETURNS INT AS $$
DECLARE v_id INT;
BEGIN
    SELECT citizen_id INTO v_id FROM citizens
     WHERE LOWER(full_name) = LOWER(TRIM(p_name)) AND phone = TRIM(p_phone);
    IF v_id IS NULL THEN
        INSERT INTO citizens (full_name, phone) VALUES (TRIM(p_name), TRIM(p_phone))
        RETURNING citizen_id INTO v_id;
    END IF;
    RETURN v_id;
END $$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION fn_get_or_create_district(p_name TEXT) RETURNS INT AS $$
DECLARE v_id INT;
BEGIN
    SELECT district_id INTO v_id FROM districts WHERE LOWER(name) = LOWER(TRIM(p_name));
    IF v_id IS NULL THEN
        INSERT INTO districts (name) VALUES (TRIM(p_name)) RETURNING district_id INTO v_id;
    END IF;
    RETURN v_id;
END $$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION fn_get_or_create_department(p_name TEXT) RETURNS INT AS $$
DECLARE v_id INT;
BEGIN
    SELECT department_id INTO v_id FROM departments WHERE LOWER(name) = LOWER(TRIM(p_name));
    IF v_id IS NULL THEN
        INSERT INTO departments (name) VALUES (TRIM(p_name)) RETURNING department_id INTO v_id;
    END IF;
    RETURN v_id;
END $$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION fn_get_or_create_category(p_name TEXT) RETURNS INT AS $$
DECLARE v_id INT;
BEGIN
    SELECT category_id INTO v_id FROM categories WHERE LOWER(name) = LOWER(TRIM(p_name));
    IF v_id IS NULL THEN
        INSERT INTO categories (name, default_department_id)
        VALUES (TRIM(p_name), fn_get_or_create_department('General Public Services'))
        RETURNING category_id INTO v_id;
    END IF;
    RETURN v_id;
END $$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION fn_status_id(p_name TEXT) RETURNS SMALLINT AS $$
DECLARE v_id SMALLINT;
BEGIN
    SELECT status_id INTO v_id FROM statuses WHERE LOWER(name) = LOWER(TRIM(p_name));
    IF v_id IS NULL THEN
        RAISE EXCEPTION 'Unknown status: %', p_name USING ERRCODE = '22023';
    END IF;
    RETURN v_id;
END $$ LANGUAGE plpgsql;

-- A4. Dashboard numbers (same four counts as the statistic cards in the GUI)
CREATE OR REPLACE FUNCTION fn_complaint_stats()
RETURNS TABLE (total BIGINT, open BIGINT, resolved BIGINT, critical BIGINT) AS $$
    SELECT COUNT(*),
           COUNT(*) FILTER (WHERE NOT s.is_resolved),
           COUNT(*) FILTER (WHERE s.is_resolved),
           COUNT(*) FILTER (WHERE r.priority >= 70)
      FROM complaint_records r
      JOIN statuses s ON s.status_id = r.status_id;
$$ LANGUAGE sql STABLE;

-- =====================================================================
--  B. TRIGGERS ON THE MAIN TABLE
-- =====================================================================

-- B1. BEFORE insert/update: keep priority, updated_at and resolved_at correct
CREATE OR REPLACE FUNCTION trg_complaint_before() RETURNS TRIGGER AS $$
DECLARE
    v_category TEXT;
    v_resolved BOOLEAN;
BEGIN
    SELECT name INTO v_category FROM categories WHERE category_id = NEW.category_id;
    NEW.priority := fn_compute_priority(NEW.severity, v_category);

    SELECT is_resolved INTO v_resolved FROM statuses WHERE status_id = NEW.status_id;
    IF v_resolved THEN
        NEW.resolved_at := COALESCE(NEW.resolved_at, NOW());
    ELSE
        NEW.resolved_at := NULL;
    END IF;

    IF TG_OP = 'UPDATE' THEN
        NEW.updated_at := NOW();
    END IF;
    RETURN NEW;
END $$ LANGUAGE plpgsql;

CREATE TRIGGER trg_complaint_before
    BEFORE INSERT OR UPDATE ON complaint_records
    FOR EACH ROW EXECUTE FUNCTION trg_complaint_before();

-- B2. AFTER insert/update: write every status change to the history table
CREATE OR REPLACE FUNCTION trg_complaint_history() RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO complaint_status_history (complaint_id, old_status_id, new_status_id)
        VALUES (NEW.complaint_id, NULL, NEW.status_id);
    ELSIF NEW.status_id IS DISTINCT FROM OLD.status_id THEN
        INSERT INTO complaint_status_history (complaint_id, old_status_id, new_status_id)
        VALUES (NEW.complaint_id, OLD.status_id, NEW.status_id);
    END IF;
    RETURN NULL;
END $$ LANGUAGE plpgsql;

CREATE TRIGGER trg_complaint_history
    AFTER INSERT OR UPDATE ON complaint_records
    FOR EACH ROW EXECUTE FUNCTION trg_complaint_history();

-- =====================================================================
--  C. VIEWS
-- =====================================================================

-- C1. Full readable picture of each complaint (joins all lookup tables)
CREATE VIEW v_complaint_details AS
SELECT r.complaint_id, r.tracking_id, c.full_name AS citizen_name, c.phone AS citizen_phone,
       d.name AS district, cat.name AS category, dep.name AS department,
       s.name AS status, r.severity, r.priority, r.title, r.description,
       r.created_at, r.updated_at, r.resolved_at,
       ROUND(EXTRACT(EPOCH FROM (COALESCE(r.resolved_at, NOW()) - r.created_at)) / 86400.0, 1) AS days_open
  FROM complaint_records r
  JOIN citizens    c   ON c.citizen_id     = r.citizen_id
  JOIN districts   d   ON d.district_id    = r.district_id
  JOIN categories  cat ON cat.category_id  = r.category_id
  JOIN departments dep ON dep.department_id = r.department_id
  JOIN statuses    s   ON s.status_id      = r.status_id;

-- C2. Workload of every department (departments with no complaints still show)
CREATE VIEW v_department_workload AS
SELECT dep.name AS department,
       COUNT(r.complaint_id)                                 AS total,
       COUNT(*) FILTER (WHERE s.name = 'Pending')            AS pending,
       COUNT(*) FILTER (WHERE s.name = 'In Progress')        AS in_progress,
       COUNT(*) FILTER (WHERE s.name = 'Resolved')           AS resolved,
       COUNT(*) FILTER (WHERE s.name = 'Rejected')           AS rejected,
       COALESCE(ROUND(AVG(r.priority), 1), 0)                AS avg_priority
  FROM departments dep
  LEFT JOIN complaint_records r ON r.department_id = dep.department_id
  LEFT JOIN statuses s          ON s.status_id     = r.status_id
 GROUP BY dep.name;

-- C3. Unresolved complaints with priority 70 or more (need urgent action)
CREATE VIEW v_critical_complaints AS
SELECT tracking_id, citizen_name, district, category, department, status, priority, title, created_at
  FROM v_complaint_details
 WHERE priority >= 70 AND status <> 'Resolved'
 ORDER BY priority DESC, created_at;

-- C4. "complaints" - the name the Python application already queries.
--     It looks like the old flat table, but reads from the normalised tables.
CREATE VIEW complaints AS
SELECT r.tracking_id::VARCHAR(32)                       AS tracking_id,
       c.full_name::VARCHAR(120)                        AS citizen_name,
       c.phone::VARCHAR(40)                             AS citizen_phone,
       d.name::VARCHAR(120)                             AS district,
       cat.name::VARCHAR(50)                            AS category,
       r.title                                          AS title,
       r.description                                    AS description,
       r.severity::INTEGER                              AS severity,
       s.name::VARCHAR(40)                              AS status,
       r.priority::INTEGER                              AS priority,
       dep.name::VARCHAR(150)                           AS department,
       TO_CHAR(r.created_at, 'YYYY-MM-DD HH24:MI:SS')   AS created_at
  FROM complaint_records r
  JOIN citizens    c   ON c.citizen_id      = r.citizen_id
  JOIN districts   d   ON d.district_id     = r.district_id
  JOIN categories  cat ON cat.category_id   = r.category_id
  JOIN departments dep ON dep.department_id = r.department_id
  JOIN statuses    s   ON s.status_id       = r.status_id;

-- C5. Make the view writable: INSTEAD OF triggers send INSERT / UPDATE / DELETE
--     to the real tables, so the GUI's CRUD buttons work with no code change.
CREATE OR REPLACE FUNCTION trg_complaints_view_insert() RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO complaint_records
        (tracking_id, citizen_id, district_id, category_id, department_id,
         status_id, title, description, severity, created_at)
    VALUES (
        NEW.tracking_id,
        fn_get_or_create_citizen(NEW.citizen_name, NEW.citizen_phone),
        fn_get_or_create_district(NEW.district),
        fn_get_or_create_category(NEW.category),
        COALESCE(
            CASE WHEN NULLIF(TRIM(NEW.department), '') IS NOT NULL
                 THEN fn_get_or_create_department(NEW.department) END,
            (SELECT default_department_id FROM categories WHERE category_id = fn_get_or_create_category(NEW.category))),
        fn_status_id(COALESCE(NULLIF(NEW.status, ''), 'Pending')),
        NEW.title, NEW.description, NEW.severity,
        COALESCE(NULLIF(NEW.created_at, '')::TIMESTAMP, NOW()));
    RETURN NEW;
END $$ LANGUAGE plpgsql;

CREATE TRIGGER trg_complaints_view_insert
    INSTEAD OF INSERT ON complaints
    FOR EACH ROW EXECUTE FUNCTION trg_complaints_view_insert();

CREATE OR REPLACE FUNCTION trg_complaints_view_update() RETURNS TRIGGER AS $$
BEGIN
    UPDATE complaint_records SET
        citizen_id    = fn_get_or_create_citizen(NEW.citizen_name, NEW.citizen_phone),
        district_id   = fn_get_or_create_district(NEW.district),
        category_id   = fn_get_or_create_category(NEW.category),
        department_id = COALESCE(
            CASE WHEN NULLIF(TRIM(NEW.department), '') IS NOT NULL
                 THEN fn_get_or_create_department(NEW.department) END,
            department_id),
        status_id     = fn_status_id(NEW.status),
        title         = NEW.title,
        description   = NEW.description,
        severity      = NEW.severity
     WHERE tracking_id = OLD.tracking_id;
    RETURN NEW;
END $$ LANGUAGE plpgsql;

CREATE TRIGGER trg_complaints_view_update
    INSTEAD OF UPDATE ON complaints
    FOR EACH ROW EXECUTE FUNCTION trg_complaints_view_update();

CREATE OR REPLACE FUNCTION trg_complaints_view_delete() RETURNS TRIGGER AS $$
BEGIN
    DELETE FROM complaint_records WHERE tracking_id = OLD.tracking_id;
    RETURN OLD;
END $$ LANGUAGE plpgsql;

CREATE TRIGGER trg_complaints_view_delete
    INSTEAD OF DELETE ON complaints
    FOR EACH ROW EXECUTE FUNCTION trg_complaints_view_delete();

-- =====================================================================
--  D. STORED PROCEDURES (call them with CALL ...)
-- =====================================================================

-- D1. Register a complaint; the department comes from the category, the
--     priority from the trigger, and the new tracking ID is returned.
CREATE OR REPLACE PROCEDURE sp_add_complaint(
    p_name TEXT, p_phone TEXT, p_district TEXT, p_category TEXT,
    p_title TEXT, p_description TEXT, p_severity INT,
    INOUT p_tracking_id VARCHAR DEFAULT NULL)
LANGUAGE plpgsql AS $$
DECLARE v_cat INT;
BEGIN
    v_cat := fn_get_or_create_category(p_category);
    p_tracking_id := fn_generate_tracking_id();
    INSERT INTO complaint_records
        (tracking_id, citizen_id, district_id, category_id, department_id,
         status_id, title, description, severity)
    SELECT p_tracking_id,
           fn_get_or_create_citizen(p_name, p_phone),
           fn_get_or_create_district(p_district),
           v_cat, c.default_department_id, 1, p_title, p_description, p_severity
      FROM categories c WHERE c.category_id = v_cat;
END $$;

-- D2. Change the status of one complaint (history is written by the trigger)
CREATE OR REPLACE PROCEDURE sp_update_complaint_status(p_tracking_id TEXT, p_status TEXT)
LANGUAGE plpgsql AS $$
BEGIN
    UPDATE complaint_records SET status_id = fn_status_id(p_status)
     WHERE tracking_id = p_tracking_id;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Complaint % does not exist', p_tracking_id USING ERRCODE = 'P0002';
    END IF;
END $$;

-- D3. Move a complaint to another department
CREATE OR REPLACE PROCEDURE sp_transfer_complaint(p_tracking_id TEXT, p_department TEXT)
LANGUAGE plpgsql AS $$
DECLARE v_dep INT;
BEGIN
    SELECT department_id INTO v_dep FROM departments WHERE LOWER(name) = LOWER(TRIM(p_department));
    IF v_dep IS NULL THEN
        RAISE EXCEPTION 'Unknown department: %', p_department USING ERRCODE = '22023';
    END IF;
    UPDATE complaint_records SET department_id = v_dep WHERE tracking_id = p_tracking_id;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Complaint % does not exist', p_tracking_id USING ERRCODE = 'P0002';
    END IF;
END $$;

COMMIT;
