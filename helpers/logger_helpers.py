"""
------------------------------------------------------------------------------------
Module Name: logger_helpers
------------------------------------------------------------------------------------
This module provides **logging-related utility helpers** used across the ETL system.

It is responsible for:
- Resolving the filesystem path for log files
- Ensuring log directories exist
- Providing standardized UTC timestamps for logging

These helpers are intentionally lightweight and **logging-framework agnostic**,
allowing them to be safely used during early bootstrap phases.

------------------------------------------------------------------------------------
Responsibilities
------------------------------------------------------------------------------------
- Resolve log file paths using project-relative configuration
- Create log directories if missing
- Provide UTC timestamps using configurable formats

------------------------------------------------------------------------------------
Design Notes
------------------------------------------------------------------------------------
- Relies on utility_helpers for project root and config resolution
- Uses UTC time exclusively for consistency across pipelines
- Contains no logging configuration or handler setup logic
------------------------------------------------------------------------------------
"""

from datetime import datetime, timezone

import utility_helpers


def get_log_path():
    """
    Purpose: Resolve the full filesystem path for the ETL log file.

    :return: Path to the log file
    """
    project_root_dir = utility_helpers.get_project_root_dir_path()
    log_file_dir = utility_helpers.get_config_data(
        "logger_config.json",
        "destination"
    )
    log_file_name = utility_helpers.get_config_data(
        "logger_config.json",
        "file_name"
    )

    (project_root_dir / log_file_dir).mkdir(exist_ok=True)
    return project_root_dir / log_file_dir / log_file_name


def get_utc_time():
    """
    Purpose: Return the current UTC time formatted for logging.

    :return: Formatted UTC timestamp string
    """
    now = datetime.now(timezone.utc)
    date_format = utility_helpers.get_config_data(
        "logger_config.json",
        "date_format"
    )
    return now.strftime(date_format)
