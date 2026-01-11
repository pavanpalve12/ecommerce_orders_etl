import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

import utility_helpers

def get_log_path():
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
    now = datetime.now(timezone.utc)
    date_format = utility_helpers.get_config_data(
        "logger_config.json"
        "date_format"
    )
    return now.strftime(date_format)
