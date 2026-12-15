[README (3).md](https://github.com/user-attachments/files/36353320/README.3.md)
# Citizen Complaint System

A desktop application for recording, routing and tracking public service complaints from citizens.
Built by **Group 9**, Limkokwing University of Creative Technology, Sierra Leone, for the
**OOP 1** (Python / PyQt6) and **Database Systems** (PostgreSQL) projects.

| Part | Technology |
|------|------------|
| Front end | Python 3.10+, PyQt6 (GUI only) |
| Back end | PostgreSQL, accessed with psycopg2 |
| Concepts | Classes, data structures, encapsulation, inheritance, polymorphism; 3NF design, views, indexes, functions, stored procedures, triggers, transactions |

## Features

- Add, view, update and delete complaints (full CRUD) from a PyQt6 window
- Unique tracking ID for every complaint (`CMP-YYYYMMDD-XXXXXX`)
- Automatic routing of each complaint to the responsible department
- Priority score (0-100) calculated from severity and category; 70 or more is **Critical**
- Search box, category filter, sortable table and dashboard cards (Total, Open, Resolved, Critical)
- Secure login with salted PBKDF2 password hashing, lockout after 5 failed attempts
- Roles: **admin** (full access, add users, delete) and **officer** (add and update only)
- History of every status change, kept by a database trigger

## Project structure

```
.
├── main_gui.py          # application entry point and main window
├── login_dialog.py      # login and add-user windows
├── manager.py           # ComplaintManager: business rules
├── models.py            # Complaint class, routing and priority rules
├── database.py          # DatabaseManager: PostgreSQL connection and CRUD
├── auth.py              # AuthManager and User: login, hashing, roles
├── config.py            # database settings, categories and statuses
├── theme.py             # colours and Qt style sheet
├── database/
│   ├── 01_schema.sql                  # tables, keys, constraints, indexes, reference data
│   ├── 02_functions_triggers_views.sql# functions, procedures, triggers, views
│   ├── 03_sample_data.sql             # sample citizens and complaints
│   └── 04_queries.sql                 # demonstration queries
└── docs/                # project documentation, database report and presentation
```

## Requirements

- Python 3.10 or newer
- PostgreSQL 13 or newer (with pgAdmin or `psql`)
- Python packages: `PyQt6` and `psycopg2-binary`

## Installation

**1. Get the code**

```bash
git clone <repository-url>
cd <repository-folder>
```

**2. Install the Python packages**

```bash
pip install PyQt6 psycopg2-binary
```

**3. Create the database**

```bash
psql -U postgres -c "CREATE DATABASE complaint_db;"
```

**4. Run the SQL scripts in this order** (from the project folder)

```bash
psql -U postgres -d complaint_db -f database/01_schema.sql
psql -U postgres -d complaint_db -f database/02_functions_triggers_views.sql
psql -U postgres -d complaint_db -f database/03_sample_data.sql
```

You can also open each file in the pgAdmin Query Tool and run it. `04_queries.sql` is optional; it holds
the queries used to demonstrate the database.

> Run the scripts **before** starting the application for the first time. Re-running `01_schema.sql`
> deletes existing complaint data.

**5. Set the database connection**

Open `config.py` and set `host`, `port`, `dbname`, `user` and `password` in `DBConfig` to match your
PostgreSQL installation.

> **Security:** never upload your real database password to GitHub. Change it locally and keep it out of
> your commits.

**6. Run the application**

```bash
python main_gui.py
```

## First use

1. On the first start there are no accounts, so the login window asks you to **create the administrator**
   account (password: at least 8 characters, letters and numbers).
2. Sign in and add complaints with the form on the left; they appear in the table with a tracking ID,
   department and priority.
3. Select a row to edit it and press **Update**. Administrators can also **Delete** and **Add user**.

## How the database works

The data is stored in third normal form: `citizens`, `districts`, `categories`, `departments`,
`statuses`, `complaint_records` and `complaint_status_history`, plus the `users` table.

The Python code was written for a single table called `complaints`. The database provides a **view with
that name and the same columns**, with `INSTEAD OF` triggers that write to the real tables, so the
application works unchanged.

| Feature | Objects |
|---------|---------|
| Views | `v_complaint_details`, `v_department_workload`, `v_critical_complaints`, `complaints` |
| Functions | `fn_generate_tracking_id`, `fn_compute_priority`, `fn_complaint_stats`, `fn_get_or_create_*` |
| Stored procedures | `sp_add_complaint`, `sp_update_complaint_status`, `sp_transfer_complaint` |
| Triggers | priority / dates (`trg_complaint_before`), status history (`trg_complaint_history`), writable view |
| Indexes | status, category, department, district, citizen, priority, created date, phone |

Example:

```sql
CALL sp_update_complaint_status('CMP-20261105-C3D4E5', 'In Progress');
SELECT * FROM v_department_workload;
SELECT * FROM fn_complaint_stats();
```

## Digital Public Goods

- Supports **SDG 16** (peace, justice and strong institutions) by making public services accountable
- Built only with open-source software; runs on Windows, macOS and Linux
- Collects only the data needed to handle a complaint; passwords are stored as salted hashes
- Do-no-harm by design: role-based access, input validation and delete confirmation

## Screenshots

_Add screenshots of the login window, main window and pgAdmin tables here._

## Team - Group 3

1. Mohamed Sheriff (Group Leader)
2. Abubakar Bah
3. Solomon George Tucker
4. Josephus P. Paris
5. Michael Bangura
6. Henry Melvin Manning
7. Saidu Kamara

## License

_Add a license file (for example MIT) before publishing, so the project can be reused as an open-source Digital Public Good._
