"""
------------------------------------------------------------------------------------
Module Name: utility_helpers
------------------------------------------------------------------------------------
This module provides **core utility helper functions** used across the ETL system.

It is responsible for:
- Resolving project-relative filesystem paths
- Loading configuration data from JSON files
- Resolving database and DDL script locations
- Generating unique run identifiers for ETL executions

These helpers are **foundational utilities** and are intentionally kept
lightweight, stateless, and side-effect free.

------------------------------------------------------------------------------------
Responsibilities
------------------------------------------------------------------------------------
- Resolve project root and config directory paths
- Load configuration values from JSON files
- Resolve database and DDL script paths dynamically
- Generate unique run identifiers

------------------------------------------------------------------------------------
Design Notes
------------------------------------------------------------------------------------
- Uses pathlib for filesystem safety and clarity
- Configuration access is centralized and JSON-based
- No ETL logic, data processing, or database operations exist here
- Safe to use during bootstrap and early pipeline stages
------------------------------------------------------------------------------------
"""

import json
import sqlite3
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


def get_run_id() -> str:
    """
    Purpose: Generate a unique run identifier for an ETL execution.

    :return: UUID-based run identifier as string
    """
    return str(uuid.uuid4())

def get_db_connection(
        db_path: Path
) -> sqlite3.Connection:
    """
    Purpose: Create and return a SQLite database connection with constraints enabled.

    :param db_path: Filesystem path to the SQLite database file
    :return: Active SQLite database connection
    """
    connection = sqlite3.connect(db_path)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection