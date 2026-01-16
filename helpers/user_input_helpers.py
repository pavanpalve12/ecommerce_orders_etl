"""
------------------------------------------------------------------------------------
Module Name: cli_parser
------------------------------------------------------------------------------------
This module defines the **command-line interface (CLI)** for the E-Commerce
Order Fulfillment ETL pipeline.

It is responsible for:
- Defining CLI arguments and usage help
- Validating user-provided inputs
- Parsing runtime options for pipeline execution

The CLI acts as the **external entry point** for triggering the ETL workflow
in a controlled and configurable manner.

------------------------------------------------------------------------------------
Responsibilities
------------------------------------------------------------------------------------
- Define CLI grammar using argparse
- Validate pipeline selection and execution flags
- Provide user-friendly help and error messages
- Return parsed inputs in dictionary form

------------------------------------------------------------------------------------
Design Notes
------------------------------------------------------------------------------------
- Uses argparse with RawDescriptionHelpFormatter for rich help text
- Input validation errors terminate execution immediately
- No ETL logic or execution exists in this module
------------------------------------------------------------------------------------
"""

import argparse
from typing import Dict


def _build_parser() -> argparse.ArgumentParser:
    """
    Purpose: Create and configure the base ArgumentParser instance.

    :return: Configured ArgumentParser object
    """
    prog = "ecomm_etl_pipeline"

    usage = (
        "ecomm_etl_pipeline "
        "--pipeline_name PIPELINE_NAME "
        "[--dry-run]"
    )

    description = (
        "Batch ETL pipeline for E-Commerce Order Fulfillment Analytics.\n\n"
        "Runs a fixed, config-driven ETL flow:\n"
        "  1) Extract  : Read and schema-validate source data\n"
        "  2) T1 Clean : Type casting and null handling\n"
        "  3) T2 Model : Build fact and dimension tables\n"
        "  4) Load     : Persist data into the warehouse\n\n"
        "The pipeline_name identifies which pipeline definition to execute."
    )

    epilog = (
        "Examples:\n"
        "  ecomm_etl_pipeline --pipeline_name ecomm_orders\n"
        "  ecomm_etl_pipeline -p ecomm_orders --dry-run\n\n"
        "Notes:\n"
        "- Dry-run executes all stages except database writes.\n"
        "- Validation failures stop the pipeline immediately."
    )

    formatter_class = argparse.RawDescriptionHelpFormatter

    parser = argparse.ArgumentParser(
        prog=prog,
        usage=usage,
        description=description,
        epilog=epilog,
        formatter_class=formatter_class
    )

    return parser


def _build_user_inputs() -> argparse.ArgumentParser:
    """
    Purpose: Define and attach user-facing CLI arguments.

    :return: ArgumentParser with user input definitions
    """
    parser = _build_parser()

    parser.add_argument(
        "--pipeline_name", "-p",
        dest="pipeline_name",
        type=str,
        choices=[
          "order_fulfillment_fact",
          "customers_dim",
          "products_dim",
          "carriers_dim",
          "return_reason_dim",
          "date_dim"
    ],
        help="pipeline_name"
    )

    parser.add_argument(
        "--dry-run", "-d",
        dest="dry_run",
        type=bool,
        choices=[True, False],
        help="validate config + connectivity only"
    )

    return parser


def parse_user_inputs() -> Dict[str, Any]:
    """
    Purpose: Parse and validate CLI arguments provided by the user.

    :return: Dictionary of parsed user inputs
    """
    parser = _build_user_inputs()

    try:
        args = parser.parse_args()
        user_inputs = vars(args)
    except SystemExit:
        print(
            f"\n{'-' * 50}\n"
            f"{'Incorrect user input provided.'.upper()}\n"
            f"{'-' * 50}\n"
        )
        parser.print_help()
        exit(1)
    else:
        return user_inputs
