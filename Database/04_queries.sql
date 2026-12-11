-- =====================================================================
--  Citizen Complaint System  -  PostgreSQL backend (Database Systems)
--  File 4 of 4: SQL queries for the presentation / demonstration
--  Run each block on its own in pgAdmin's Query Tool (or psql -f).
--  Destructive examples are wrapped in BEGIN ... ROLLBACK, so the sample
--  data is left unchanged.
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1. READ: basic SELECT, filtering and sorting
-- ---------------------------------------------------------------------
SELECT tracking_id, title, severity, priority, status
  FROM v_complaint_details
 WHERE status <> 'Resolved'
 ORDER BY priority DESC, created_at;

-- 2. Search by word in the title or description (like the GUI search box)
SELECT tracking_id, title, district
  FROM v_complaint_details
 WHERE title ILIKE '%water%' OR description ILIKE '%water%';

-- ---------------------------------------------------------------------
-- 3. JOINS: complaints with citizen, district and department
-- ---------------------------------------------------------------------
SELECT r.tracking_id, c.full_name, c.phone, d.name AS district, dep.name AS department
  FROM complaint_records r
  JOIN citizens    c   ON c.citizen_id      = r.citizen_id
  JOIN districts   d   ON d.district_id     = r.district_id
  JOIN departments dep ON dep.department_id = r.department_id
 ORDER BY d.name;

-- ---------------------------------------------------------------------
-- 4. AGGREGATES: GROUP BY, COUNT, AVG, HAVING
-- ---------------------------------------------------------------------
SELECT d.name AS district, COUNT(*) AS complaints, ROUND(AVG(r.priority), 1) AS avg_priority
  FROM complaint_records r JOIN districts d ON d.district_id = r.district_id
 GROUP BY d.name
 ORDER BY complaints DESC, d.name;

SELECT cat.name AS category, COUNT(*) AS complaints
  FROM complaint_records r JOIN categories cat ON cat.category_id = r.category_id
 GROUP BY cat.name
HAVING COUNT(*) >= 2;

-- ---------------------------------------------------------------------
-- 5. SUBQUERIES
-- ---------------------------------------------------------------------
-- Complaints with a priority above the average
SELECT tracking_id, title, priority
  FROM complaint_records
 WHERE priority > (SELECT AVG(priority) FROM complaint_records)
 ORDER BY priority DESC;

-- Citizens who have filed more than one complaint
SELECT full_name, phone
  FROM citizens
 WHERE citizen_id IN (SELECT citizen_id FROM complaint_records
                       GROUP BY citizen_id HAVING COUNT(*) > 1);

-- Citizens with no complaints at all (LEFT JOIN + NULL test)
SELECT c.full_name
  FROM citizens c LEFT JOIN complaint_records r ON r.citizen_id = c.citizen_id
 WHERE r.complaint_id IS NULL;

-- ---------------------------------------------------------------------
-- 6. VIEWS, FUNCTIONS
-- ---------------------------------------------------------------------
SELECT * FROM v_department_workload ORDER BY total DESC;
SELECT * FROM v_critical_complaints;
SELECT * FROM fn_complaint_stats();                    -- total, open, resolved, critical
SELECT fn_compute_priority(5, 'Water Supply') AS priority_for_severity_5_water;   -- 80

-- ---------------------------------------------------------------------
-- 7. CREATE (INSERT) with a stored procedure
--    (the department comes from the category, priority from the trigger)
-- ---------------------------------------------------------------------
BEGIN;
CALL sp_add_complaint('Demo Citizen', '+23275123456', 'Bo', 'Health Services',
                      'Demo: clinic closed', 'The clinic has been closed all week.', 4, NULL);
SELECT tracking_id, department, status, priority
  FROM v_complaint_details WHERE citizen_name = 'Demo Citizen';
ROLLBACK;                                              -- demo only, nothing is kept

-- ---------------------------------------------------------------------
-- 8. UPDATE with a procedure, then see the trigger-written history
-- ---------------------------------------------------------------------
BEGIN;
CALL sp_update_complaint_status('CMP-20261105-C3D4E5', 'In Progress');
SELECT h.changed_at, os.name AS from_status, ns.name AS to_status, h.changed_by
  FROM complaint_status_history h
  JOIN complaint_records r ON r.complaint_id = h.complaint_id
  LEFT JOIN statuses os ON os.status_id = h.old_status_id
  JOIN statuses ns ON ns.status_id = h.new_status_id
 WHERE r.tracking_id = 'CMP-20261105-C3D4E5'
 ORDER BY h.history_id;
ROLLBACK;

-- 9. Transfer a complaint to another department
BEGIN;
CALL sp_transfer_complaint('CMP-20261203-F2A3B4', 'General Public Services');
SELECT tracking_id, department FROM v_complaint_details WHERE tracking_id = 'CMP-20261203-F2A3B4';
ROLLBACK;

-- ---------------------------------------------------------------------
-- 10. CRUD through the "complaints" view (exactly what the Python app sends)
-- ---------------------------------------------------------------------
BEGIN;
INSERT INTO complaints (tracking_id, citizen_name, citizen_phone, district, category,
                        title, description, severity, status, priority, department, created_at)
VALUES ('CMP-20261211-AAAAAA', 'View Demo', '+23275999999', 'Kono', 'Electricity',
        'Transformer burnt', 'The transformer burnt out last night.', 4, 'Pending', 0,
        'Energy & Power Department', '2026-12-11 09:00:00');

UPDATE complaints SET status = 'Resolved' WHERE tracking_id = 'CMP-20261211-AAAAAA';
SELECT tracking_id, status, priority, department FROM complaints WHERE tracking_id = 'CMP-20261211-AAAAAA';

DELETE FROM complaints WHERE tracking_id = 'CMP-20261211-AAAAAA';
ROLLBACK;

-- ---------------------------------------------------------------------
-- 11. TRIGGER proof: priority is always recalculated by the database
-- ---------------------------------------------------------------------
BEGIN;
INSERT INTO complaints (tracking_id, citizen_name, citizen_phone, district, category,
                        title, description, severity, status, priority, department, created_at)
VALUES ('CMP-20261211-BBBBBB', 'Trigger Demo', '+23275888888', 'Bo', 'Water Supply',
        'Trigger test', 'Sending a fake priority of 5.', 5, 'Pending', 5, 'Water & Sanitation Department',
        '2026-12-11 09:30:00');
SELECT tracking_id, priority FROM complaints WHERE tracking_id = 'CMP-20261211-BBBBBB';   -- 80, not 5
ROLLBACK;

-- ---------------------------------------------------------------------
-- 12. CONSTRAINTS in action (each of these must fail)
-- ---------------------------------------------------------------------
-- a) severity outside 1-5
-- INSERT INTO complaint_records (tracking_id, citizen_id, district_id, category_id, department_id, status_id, title, description, severity)
-- VALUES ('CMP-20261211-CCCCCC', 1, 1, 1, 1, 1, 'x', 'x', 9);
-- b) citizen that does not exist (foreign key)
-- INSERT INTO complaint_records (tracking_id, citizen_id, district_id, category_id, department_id, status_id, title, description, severity)
-- VALUES ('CMP-20261211-DDDDDD', 9999, 1, 1, 1, 1, 'x', 'x', 3);
-- c) deleting a department that is in use (ON DELETE RESTRICT)
-- DELETE FROM departments WHERE name = 'Ministry of Health';
-- (remove the leading -- from one statement at a time to demonstrate it)

-- ---------------------------------------------------------------------
-- 13. TRANSACTION: all-or-nothing (BEGIN / SAVEPOINT / ROLLBACK / COMMIT)
-- ---------------------------------------------------------------------
BEGIN;
CALL sp_update_complaint_status('CMP-20261110-E5F6A7', 'In Progress');
SAVEPOINT before_transfer;
CALL sp_transfer_complaint('CMP-20261110-E5F6A7', 'Ministry of Health');
ROLLBACK TO SAVEPOINT before_transfer;                 -- undo only the transfer
SELECT tracking_id, status, department FROM v_complaint_details WHERE tracking_id = 'CMP-20261110-E5F6A7';
ROLLBACK;                                              -- use COMMIT; to keep the changes

-- ---------------------------------------------------------------------
-- 14. INDEX in use (shows the query plan)
-- ---------------------------------------------------------------------
EXPLAIN SELECT * FROM complaint_records WHERE status_id = 1;
