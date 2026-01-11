"""
------------------------------------------------------------------------------------
Module Name: etl_logger
------------------------------------------------------------------------------------
This module provides a **centralized logging utility** for the ETL system.

It is responsible for:
- Creating and configuring a rotating file-based logger
- Applying standardized log formatting across pipelines
- Attaching contextual metadata (pipeline name, run ID) to log records
- Ensuring idempotent logger initialization (no duplicate handlers)

The logger produced by this module is intended to be reused across
all ETL stages (Extract, Transform, Load) and helper utilities.

------------------------------------------------------------------------------------
Responsibilities
------------------------------------------------------------------------------------
- Resolve log file paths via helper utilities
- Load logger configuration from external config
- Configure RotatingFileHandler with size-based rotation
- Return a base logger or a context-aware LoggerAdapter

------------------------------------------------------------------------------------
Design Notes
------------------------------------------------------------------------------------
- Uses Python's built-in logging framework
- Log rotation is size-based (MB granularity)
- LoggerAdapter is used for pipeline/run-level context injection
- Handler creation is guarded to avoid duplicate logs
- No ETL logic exists in this module
------------------------------------------------------------------------------------
"""

import logging
from logging import Logger, LoggerAdapter
from logging.handlers import RotatingFileHandler
from typing import Any

from helpers import logger_helpers as log_help


def get_logger(
        pipeline_name: str | None = None,
        run_id: str | None = None
) -> LoggerAdapter[Logger | LoggerAdapter[Any] | Any] | Logger:
    """
    Purpose: Create or retrieve a configured ETL logger with optional runtime context.

    :param pipeline_name: Optional pipeline identifier for contextual logging
    :param run_id: Optional execution run identifier for contextual logging
    :return: Logger or LoggerAdapter instance configured for ETL logging
    """
    # ------------------------------------------------------------------------------
    # Get Log File Path
    # ------------------------------------------------------------------------------
    log_file = log_help.get_log_path()

    # ------------------------------------------------------------------------------
    # Get Logger Config Data
    # ------------------------------------------------------------------------------
    config_data = log_help.get_logger_config_data()

    # ------------------------------------------------------------------------------
    # Create logger and set level
    # ------------------------------------------------------------------------------
    logger = logging.getLogger(name=config_data["logger_name"])
    logger.setLevel(level=config_data["level"])

    # ------------------------------------------------------------------------------
    # Create handler and specify format
    # ------------------------------------------------------------------------------
    if not logger.handlers:
        log_handler = RotatingFileHandler(
            filename=log_file,
            maxBytes=config_data["max_size"] * 1024 * 1024,
            backupCount=config_data["backup_count"]
        )

        # ---------------------------------------------------------------------------
        # Specify format
        # ---------------------------------------------------------------------------
        log_format = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(module)s | %(pipeline_name)s | %(run_id)s | %(message)s"
        )
        log_handler.setFormatter(log_format)

        # ---------------------------------------------------------------------------
        # Add Handler
        # ---------------------------------------------------------------------------
        logger.addHandler(log_handler)
        logger.propagate = False

    # ---------------------------------------------------------------------------
    # Add extra arguments to logger if specified
    # ---------------------------------------------------------------------------
    if pipeline_name and run_id:
        return logging.LoggerAdapter(
            logger=logger,
            extra={
                "pipeline_name": pipeline_name,
                "run_id": run_id
            }
        )

    return logger
