"""
------------------------------------------------------------------------------------
Module Name: init_warehouse_db
------------------------------------------------------------------------------------
This module initializes the **ETL warehouse database** used for storing
analytics-ready dimensional and fact tables in the Retail Sales ETL system.

It performs the following actions:
- Resolves the warehouse database file path
- Creates the database directory if it does not exist
- Loads and executes the warehouse DDL SQL script
- Enables SQLite foreign key constraints
- Commits schema creation in a transactional manner

This script is intended to be executed during **initial environment setup**
and is safe to re-run during development.

------------------------------------------------------------------------------------
Responsibilities
------------------------------------------------------------------------------------
- Initialize the warehouse database schema
- Execute multi-statement DDL scripts
- Enforce SQLite foreign key constraints
- Handle rollback on initialization failure

------------------------------------------------------------------------------------
Design Notes
------------------------------------------------------------------------------------
- Uses SQLite as a lightweight analytical warehouse for local development
- Relies on utility helpers for path resolution
- Uses print statements instead of logging (bootstrap-safe)
- Contains no ETL runtime or transformation logic
- Script-style execution; no public functions defined
------------------------------------------------------------------------------------
"""

import sqlite3

from helpers import utility_helpers

# ====================================================================================
# Get control database file
# ====================================================================================
db_path = utility_helpers.get_db_path("warehouse")
db_path.parent.mkdir(exist_ok=True)
print(f"DB Path -> {db_path}")

# ====================================================================================
# Get ddl script for control db schema
# ====================================================================================
ddl_path = utility_helpers.get_ddl_script_path("warehouse")

if not ddl_path.exists():
    raise FileNotFoundError(f"DDL Script is not found: {ddl_path}")
print(f"DDL Path -> {ddl_path}")

# ====================================================================================
# Connect to control DB & execute ddl script
# ====================================================================================
warehouse_connection = None
try:
    warehouse_connection = sqlite3.connect(database=db_path)
    warehouse_connection.execute("PRAGMA foreign_keys = ON")

    with ddl_path.open() as ddl_file:
        warehouse_connection.executescript(ddl_file.read())

    warehouse_connection.commit()
    print(f"Control DB {db_path.name} is initialized and stored at {db_path.parent}")
except sqlite3.Error as err:
    if warehouse_connection:
        warehouse_connection.rollback()
    raise RuntimeError(f"SQLite error during control DB init: {err}")
except FileNotFoundError as err:
    raise RuntimeError(f"DDL file not found: {err}")
finally:
    if warehouse_connection:
        warehouse_connection.close()
