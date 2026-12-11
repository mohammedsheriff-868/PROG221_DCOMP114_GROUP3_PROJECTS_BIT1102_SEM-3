-- =====================================================================
--  Citizen Complaint System  -  PostgreSQL backend (Database Systems)
--  File 3 of 4: realistic sample data
--  Run AFTER 01_schema.sql AND 02_functions_triggers_views.sql
--  (the triggers calculate priority, resolved_at and the status history)
--     psql -U postgres -d complaint_db -f 03_sample_data.sql
-- =====================================================================

BEGIN;

INSERT INTO citizens (full_name, phone) VALUES
    ('Aminata Turay',    '+23276100101'),
    ('Ibrahim Sesay',    '+23277200202'),
    ('Fatmata Jalloh',   '+23278300303'),
    ('Alhaji Koroma',    '+23279400404'),
    ('Mariama Sankoh',   '+23276500505'),
    ('Sorie Conteh',     '+23277600606'),
    ('Isatu Fofanah',    '+23278700707'),
    ('Joseph Mansaray',  '+23279800808');

INSERT INTO complaint_records
    (tracking_id, citizen_id, district_id, category_id, department_id,
     status_id, title, description, severity, created_at)
SELECT v.tid, c.citizen_id, d.district_id, cat.category_id, cat.default_department_id,
       s.status_id, v.title, v.descr, v.sev, v.created::TIMESTAMP
FROM (VALUES
 ('CMP-20261102-A1B2C3','Aminata Turay',  'Western Area Urban','Water Supply',      'Resolved',   'No running water for two weeks',
  'The community tap on our street has been dry for two weeks and residents buy water from vendors.', 5, '2026-11-02 08:15:00'),
 ('CMP-20261104-B2C3D4','Ibrahim Sesay',  'Bo',                'Roads & Transport', 'In Progress','Large potholes on the Bo highway',
  'Deep potholes near the market are damaging vehicles and causing accidents.',                       4, '2026-11-04 10:30:00'),
 ('CMP-20261105-C3D4E5','Fatmata Jalloh', 'Kenema',            'Electricity',       'Pending',    'Street lights not working',
  'All street lights in the ward have been off for a month; people fear walking at night.',            3, '2026-11-05 17:45:00'),
 ('CMP-20261108-D4E5F6','Alhaji Koroma',  'Bombali',           'Health Services',   'In Progress','Clinic has no essential medicines',
  'The community health centre has run out of malaria drugs and patients are sent away.',              5, '2026-11-08 09:00:00'),
 ('CMP-20261110-E5F6A7','Mariama Sankoh', 'Western Area Rural','Sanitation & Waste','Pending',    'Uncollected rubbish near the school',
  'Rubbish has not been collected for three weeks and is blocking the drainage.',                     4, '2026-11-10 14:20:00'),
 ('CMP-20261112-F6A7B8','Sorie Conteh',   'Kono',              'Security & Police', 'Resolved',   'Night robberies in the trading area',
  'Several shops were broken into at night and there is no police patrol.',                           5, '2026-11-12 07:50:00'),
 ('CMP-20261115-A7B8C9','Isatu Fofanah',  'Port Loko',         'Education',         'Pending',    'Primary school roof leaking',
  'Classrooms flood during rain so pupils cannot attend lessons.',                                    3, '2026-11-15 11:10:00'),
 ('CMP-20261118-B8C9D0','Joseph Mansaray','Tonkolili',         'Corruption',        'Rejected',   'Payment demanded for a free service',
  'An officer asked for money before processing a free birth certificate.',                           2, '2026-11-18 13:35:00'),
 ('CMP-20261120-C9D0E1','Aminata Turay',  'Western Area Urban','Electricity',       'In Progress','Frequent power cuts in the ward',
  'Power goes off for most of the day and small businesses are losing money.',                        4, '2026-11-20 16:05:00'),
 ('CMP-20261124-D0E1F2','Ibrahim Sesay',  'Bo',                'Water Supply',      'Pending',    'Brown water from household taps',
  'Water from the pipe is brown and smells bad; children have stomach problems.',                    5, '2026-11-24 08:40:00'),
 ('CMP-20261127-E1F2A3','Fatmata Jalloh', 'Kenema',            'Administration',    'Resolved',   'Long delay for a land document',
  'A land document has been waiting for approval for six months.',                                    2, '2026-11-27 12:25:00'),
 ('CMP-20261203-F2A3B4','Mariama Sankoh', 'Western Area Rural','Roads & Transport', 'Pending',    'Bridge needs repair',
  'The wooden footbridge is cracked and unsafe for children crossing to school.',                     5, '2026-12-03 09:15:00')
) AS v(tid, cname, district, category, status, title, descr, sev, created)
JOIN citizens   c   ON c.full_name = v.cname
JOIN districts  d   ON d.name      = v.district
JOIN categories cat ON cat.name    = v.category
JOIN statuses   s   ON s.name      = v.status;

COMMIT;
