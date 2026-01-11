"""
------------------------------------------------------------------------------------
Module Name: init_control_db
------------------------------------------------------------------------------------
This module initializes the **ETL control database** used for logging
and metadata management in the Retail Sales ETL system.

It is responsible for:
- Locating the project-level `db/` and `sql/` directories
- Creating the SQLite control database file if it does not exist
- Executing the control-plane DDL script
- Enabling foreign key constraints for SQLite

This module is intended to be run **once during environment setup**
or safely re-run during development.

------------------------------------------------------------------------------------
Responsibilities
------------------------------------------------------------------------------------
- Resolve project-relative paths for database and DDL files
- Validate required directory and script presence
- Execute multi-statement SQL DDL safely
- Ensure transactional integrity during initialization

------------------------------------------------------------------------------------
Design Notes
------------------------------------------------------------------------------------
- Uses SQLite as a lightweight control-plane database
- Foreign key enforcement is explicitly enabled via PRAGMA
- No logging framework is used (bootstrap-safe)
- No ETL logic, data processing, or runtime orchestration exists here
- This module performs schema initialization only
------------------------------------------------------------------------------------
"""

import json
from pathlib import Path
from typing import Dict, Any
import uuid


def get_project_root_dir_path() -> Path:
    """
    Purpose: Resolve the absolute path of the project root directory.

    :return: Path object pointing to the project root directory
    """
    module_dir = Path(__file__).resolve().parent
    project_root_dir = module_dir.parent

    return project_root_dir


def get_config_path() -> Path:
    """
    Purpose: Resolve the path to the project-level configuration directory.

    :return: Path object pointing to the config directory
    """
    project_root_dir = get_project_root_dir_path()
    log_config_dir = project_root_dir / "config"

    return log_config_dir


def get_config_data(
        config_name: str,
        config_field: str | None = None
) -> Any | Dict[str, Any]:
    """
    Purpose: Load and optionally extract a specific field from a JSON config file.

    :param config_name: Name of the configuration file (e.g., etl_config.json)
    :param config_field: Optional key to extract from the config file
    :return: Entire config dictionary or specific field value
    """
    log_config_dir = get_config_path()
    log_config_file = log_config_dir / config_name

    with log_config_file.open("r") as config:
        config_data = json.load(config)

    if config_field:
        return config_data[config_field]

    return config_data


def get_db_path(db_type: str) -> Path:
    """
    Purpose: Resolve the filesystem path for a database based on type.

    :param db_type: Database type identifier (control / warehouse)
    :return: Path object pointing to the database file
    """
    if not db_type:
        raise ValueError("DB Type (control / warehouse) not specified.")

    project_root_dir = get_project_root_dir_path()
    db_dir_name = get_config_data(
        "etl_config.json",
        "database"
    )["db_dir"]
    db_name = get_config_data(
        "etl_config.json",
        "database"
    )[db_type.lower()]["db_name"]

    return project_root_dir / db_dir_name / db_name


def get_ddl_script_path(db_type: str) -> Path:
    """
    Purpose: Resolve the filesystem path for a DDL SQL script based on database type.

    :param db_type: Database type identifier (control / warehouse)
    :return: Path object pointing to the DDL SQL script
    """
    if not db_type:
        raise ValueError("DB Type (control / warehouse) not specified.")

    project_root_dir = get_project_root_dir_path()
    ddl_dir_name = get_config_data(
        "etl_config.json",
        "database"
    )["ddl_dir"]
    ddl_script_name = get_config_data(
        "etl_config.json",
        "database"
    )[db_type.lower()]["ddl_script"]

    return project_root_dir / ddl_dir_name / ddl_script_name


def get_run_id():
    return str(uuid.uuid4())