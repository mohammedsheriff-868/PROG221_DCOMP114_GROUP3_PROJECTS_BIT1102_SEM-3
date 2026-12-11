-- =====================================================================
--  Citizen Complaint System  -  PostgreSQL backend (Database Systems)
--  File 1 of 4: database design (tables, keys, constraints, indexes)
--
--  Run on an empty database called complaint_db:
--     psql -U postgres -c "CREATE DATABASE complaint_db;"
--     psql -U postgres -d complaint_db -f 01_schema.sql
--  WARNING: re-running this file deletes all complaint data.
-- =====================================================================

BEGIN;

-- ---------- clean re-run -------------------------------------------
-- (the Python app can create a flat "complaints" table on its own;
--  this block removes it so our normalised design can take its place)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_views  WHERE schemaname = 'public' AND viewname  = 'complaints') THEN
        DROP VIEW complaints CASCADE;
    ELSIF EXISTS (SELECT 1 FROM pg_tables WHERE schemaname = 'public' AND tablename = 'complaints') THEN
        DROP TABLE complaints CASCADE;
    END IF;
END $$;

DROP VIEW  IF EXISTS v_complaint_details, v_department_workload, v_critical_complaints CASCADE;
DROP TABLE IF EXISTS complaint_status_history, complaint_records, citizens,
                     districts, categories, departments, statuses CASCADE;

-- ---------- lookup tables ------------------------------------------
CREATE TABLE departments (
    department_id  SERIAL        PRIMARY KEY,
    name           VARCHAR(150)  NOT NULL UNIQUE
);

CREATE TABLE categories (
    category_id           SERIAL       PRIMARY KEY,
    name                  VARCHAR(50)  NOT NULL UNIQUE,
    default_department_id INTEGER      NOT NULL
        REFERENCES departments (department_id) ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE TABLE statuses (
    status_id    SMALLINT     PRIMARY KEY,
    name         VARCHAR(40)  NOT NULL UNIQUE,
    is_resolved  BOOLEAN      NOT NULL DEFAULT FALSE
);

CREATE TABLE districts (
    district_id  SERIAL        PRIMARY KEY,
    name         VARCHAR(120)  NOT NULL
);
CREATE UNIQUE INDEX uq_districts_name ON districts (LOWER(name));

-- ---------- people --------------------------------------------------
CREATE TABLE citizens (
    citizen_id  SERIAL        PRIMARY KEY,
    full_name   VARCHAR(120)  NOT NULL CHECK (LENGTH(TRIM(full_name)) > 0),
    phone       VARCHAR(40)   NOT NULL CHECK (LENGTH(TRIM(phone)) >= 7),
    created_at  TIMESTAMP     NOT NULL DEFAULT NOW()
);
CREATE UNIQUE INDEX uq_citizens_name_phone ON citizens (LOWER(full_name), phone);

-- ---------- main table ----------------------------------------------
CREATE TABLE complaint_records (
    complaint_id   SERIAL       PRIMARY KEY,
    tracking_id    VARCHAR(32)  NOT NULL UNIQUE
        CHECK (tracking_id ~ '^CMP-[0-9]{8}-[A-Z0-9]{6}$'),
    citizen_id     INTEGER      NOT NULL REFERENCES citizens (citizen_id)       ON DELETE RESTRICT,
    district_id    INTEGER      NOT NULL REFERENCES districts (district_id)     ON DELETE RESTRICT,
    category_id    INTEGER      NOT NULL REFERENCES categories (category_id)    ON DELETE RESTRICT,
    department_id  INTEGER      NOT NULL REFERENCES departments (department_id) ON DELETE RESTRICT,
    status_id      SMALLINT     NOT NULL REFERENCES statuses (status_id)        ON DELETE RESTRICT,
    title          VARCHAR(200) NOT NULL CHECK (LENGTH(TRIM(title)) > 0),
    description    TEXT         NOT NULL CHECK (LENGTH(TRIM(description)) > 0),
    severity       SMALLINT     NOT NULL CHECK (severity BETWEEN 1 AND 5),
    priority       SMALLINT     NOT NULL DEFAULT 0 CHECK (priority BETWEEN 0 AND 100),
    created_at     TIMESTAMP    NOT NULL DEFAULT NOW(),
    updated_at     TIMESTAMP    NOT NULL DEFAULT NOW(),
    resolved_at    TIMESTAMP
);

-- ---------- history (audit) -----------------------------------------
CREATE TABLE complaint_status_history (
    history_id     SERIAL       PRIMARY KEY,
    complaint_id   INTEGER      NOT NULL REFERENCES complaint_records (complaint_id) ON DELETE CASCADE,
    old_status_id  SMALLINT     REFERENCES statuses (status_id),
    new_status_id  SMALLINT     NOT NULL REFERENCES statuses (status_id),
    changed_at     TIMESTAMP    NOT NULL DEFAULT NOW(),
    changed_by     VARCHAR(63)  NOT NULL DEFAULT CURRENT_USER
);

-- ---------- application users (same definition the Python app uses) --
CREATE TABLE IF NOT EXISTS users (
    username       VARCHAR(50)  PRIMARY KEY,
    full_name      VARCHAR(120) NOT NULL,
    role           VARCHAR(20)  NOT NULL CHECK (role IN ('admin', 'officer')),
    salt           VARCHAR(64)  NOT NULL,
    password_hash  VARCHAR(128) NOT NULL,
    created_at     TIMESTAMP    NOT NULL DEFAULT NOW()
);

-- ---------- indexes (speed up the searches the GUI performs) --------
CREATE INDEX idx_complaints_status     ON complaint_records (status_id);
CREATE INDEX idx_complaints_category   ON complaint_records (category_id);
CREATE INDEX idx_complaints_department ON complaint_records (department_id);
CREATE INDEX idx_complaints_district   ON complaint_records (district_id);
CREATE INDEX idx_complaints_citizen    ON complaint_records (citizen_id);
CREATE INDEX idx_complaints_priority   ON complaint_records (priority DESC);
CREATE INDEX idx_complaints_created    ON complaint_records (created_at DESC);
CREATE INDEX idx_citizens_phone        ON citizens (phone);
CREATE INDEX idx_history_complaint     ON complaint_status_history (complaint_id);

-- ---------- reference data the application needs --------------------
INSERT INTO statuses (status_id, name, is_resolved) VALUES
    (1, 'Pending',     FALSE),
    (2, 'In Progress', FALSE),
    (3, 'Resolved',    TRUE),
    (4, 'Rejected',    FALSE);

INSERT INTO departments (name) VALUES
    ('Water & Sanitation Department'),
    ('Energy & Power Department'),
    ('Roads & Transport Department'),
    ('Ministry of Health'),
    ('Ministry of Education'),
    ('Police & Public Safety'),
    ('Anti-Corruption Commission'),
    ('General Public Services');

INSERT INTO categories (name, default_department_id)
SELECT c.name, d.department_id
FROM (VALUES
    ('Water Supply',        'Water & Sanitation Department'),
    ('Sanitation & Waste',  'Water & Sanitation Department'),
    ('Electricity',         'Energy & Power Department'),
    ('Roads & Transport',   'Roads & Transport Department'),
    ('Health Services',     'Ministry of Health'),
    ('Education',           'Ministry of Education'),
    ('Security & Police',   'Police & Public Safety'),
    ('Corruption',          'Anti-Corruption Commission'),
    ('Academics',           'Ministry of Education'),
    ('Administration',      'General Public Services'),
    ('Facilities',          'General Public Services'),
    ('Finance',             'General Public Services'),
    ('Hostel',              'General Public Services'),
    ('Other',               'General Public Services')
) AS c(name, dept) JOIN departments d ON d.name = c.dept;

INSERT INTO districts (name) VALUES
    ('Bo'), ('Bombali'), ('Bonthe'), ('Falaba'), ('Kailahun'), ('Kambia'),
    ('Karene'), ('Kenema'), ('Koinadugu'), ('Kono'), ('Moyamba'), ('Port Loko'),
    ('Pujehun'), ('Tonkolili'), ('Western Area Rural'), ('Western Area Urban');

COMMIT;
