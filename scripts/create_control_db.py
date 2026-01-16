"""
------------------------------------------------------------------------------------
Module Name: init_control_db
------------------------------------------------------------------------------------
This module initializes the **ETL control database** used for logging
and metadata management in the Retail Sales ETL system.

It performs the following actions:
- Resolves the control database file path
- Creates the database directory if it does not exist
- Loads and executes the control-plane DDL SQL script
- Enables SQLite foreign key constraints
- Commits schema creation in a transactional manner

This script is intended to be executed during **initial environment setup**
and is safe to re-run during development.

------------------------------------------------------------------------------------
Responsibilities
------------------------------------------------------------------------------------
- Initialize the control database schema
- Execute multi-statement DDL scripts
- Enforce SQLite foreign key constraints
- Handle rollback on initialization failure

------------------------------------------------------------------------------------
Design Notes
------------------------------------------------------------------------------------
- Uses SQLite for a lightweight control-plane database
- Relies on utility helpers for path resolution
- Uses print statements instead of logging (bootstrap-safe)
- Contains no ETL runtime or data processing logic
- Script-style execution; no public functions defined
------------------------------------------------------------------------------------
"""

import sqlite3

from helpers import utility_helpers

# ====================================================================================
# Get control database file
# ====================================================================================
db_path = utility_helpers.get_db_path("control")
db_path.parent.mkdir(exist_ok=True)
print(f"DB Path -> {db_path}")

# ====================================================================================
# Get ddl script for control db schema
# ====================================================================================
ddl_path = utility_helpers.get_ddl_script_path("control")

if not ddl_path.exists():
    raise FileNotFoundError(f"DDL Script is not found: {ddl_path}")
print(f"DDL Path -> {ddl_path}")

# ====================================================================================
# Connect to control DB & execute ddl script
# ====================================================================================
control_connection = None
try:
    control_connection = sqlite3.connect(database=db_path)
    control_connection.execute("PRAGMA foreign_keys = ON")

    with ddl_path.open() as ddl_file:
        control_connection.executescript(ddl_file.read())

    control_connection.commit()
    print(f"Control DB {db_path.name} is initialized and stored at {db_path.parent}")
except sqlite3.Error as err:
    if control_connection:
        control_connection.rollback()
    raise RuntimeError(f"SQLite error during control DB init: {err}")
except FileNotFoundError as err:
    raise RuntimeError(f"DDL file not found: {err}")
finally:
    if control_connection:
        control_connection.close()
