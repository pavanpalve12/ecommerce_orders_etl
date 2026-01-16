from helpers import (
    utility_helpers as uh,
    user_input_helpers as uih,
    log_table_helpers as lth,
    runner_helpers as rh
)
from logger import text_logger as tl
from etl import (
    extract,
    transform_clean,
    transform_model,
    load
)


def run_pipeline(pipeline_name: str) -> None:
    run_id = uh.get_run_id()
    logger = tl.get_logger(pipeline_name, run_id)
    control_connection, warehouse_connection = None, None
    stage_data, run_data = None, None

    try:
        logger.info("Pipeline invocation.")

        # ------------------------------------------------------------------
        # Validate pipeline
        # ------------------------------------------------------------------
        logger.info("Validating pipeline name.")
        if pipeline_name not in uh.get_config_data("validations")["pipelines"]:
            logger.error("Invalid pipeline name provided.")
        logger.info("Pipeline invoked successfully.")

        # ------------------------------------------------------------------
        # Connect to control and warehouse db
        # ------------------------------------------------------------------
        logger.info("Connecting to control db.")
        control_db_path = uh.get_db_path("control")
        control_connection = uh.get_db_connection(control_db_path)
        logger.info("Connected to control db at %s", control_db_path)

        logger.info("Connecting to warehouse db.")
        warehouse_db_path = uh.get_db_path("warehouse")
        warehouse_connection = uh.get_db_connection(warehouse_db_path)
        logger.info("Connected to warehouse db at %s", warehouse_db_path)

        # ------------------------------------------------------------------
        # Creating pipeline run
        # ------------------------------------------------------------------
        logger.info("Creating pipeline run entry in control db.")
        rh.insert_run(control_connection, run_id, pipeline_name, "started")
        logger.info("Pipeline run entry created")

        # ------------------------------------------------------------------
        # Reading config data required
        # ------------------------------------------------------------------
        config_data = uh.get_config_data(pipeline_name)
        source_file_path = uh.get_project_root_dir_path() / config_data["file_path"]
        primary_key = config_data["primary_key"]
        expected_columns = config_data["expected_columns"]
        derived_columns = config_data["expected_columns"]
        column_defaults = config_data["null_defaults"]
        column_types = config_data["type_casting"]
        null_threshold = uh.get_config_data("validations")["null_threshold"]

        # ------------------------------------------------------------------
        # EXTRACT
        # ------------------------------------------------------------------
        logger.info("Started EXTRACT stage.")
        logger.info("Source Path = %s", source_file_path)
        stage_data = rh.insert_stage(
            control_connection, run_id, "extract", "STARTED"
        )
        logger.info("EXTRACT stage logged as STARTED.")

        extracted = extract.run_extract(
            source_file_path,
            primary_key,
            expected_columns,
            null_threshold,
            logger
        )

        logger.info("EXTRACT completed | rows=%d", len(extracted))
        rh.update_stage(
            control_connection, stage_data,"success", len(extracted), len(extracted)
        )

        # ------------------------------------------------------------------
        # TRANSFORM CLEAN
        # ------------------------------------------------------------------
        logger.info("Starting TRANSFORM CLEAN")
        stage_data = rh.insert_stage(
            control_connection,
            run_id,
            "TRANSFORM_CLEAN",
            "started",
            len(extracted)
        )
        logger.info("TRANSFORM CLEAN (T1) stage logged as STARTED.")

        cleaned = transform_clean.run_transform_clean(
            extracted,
            primary_key,
            expected_columns,
            null_threshold,
            column_defaults,
            column_types,
            logger
        )
        logger.info(
            "TRANSFORM CLEAN (T1) completed | rows_before=%d | rows_after=%d",
            len(extracted),
            len(cleaned)
        )

        rh.update_stage(
            control_connection, stage_data, "success", len(extracted), len(cleaned)
        )

        # ------------------------------------------------------------------
        # TRANSFORM MODEL
        # ------------------------------------------------------------------
        logger.info("Starting TRANSFORM MODEL (T2)")
        stage_data = rh.insert_stage(
            control_connection,
            run_id,
            "TRANSFORM_CLEAN",
            "started",
            len(cleaned)
        )

        transformed = transform_model.run_transform_model(
            pipeline_name,
            cleaned,
            primary_key,
            expected_columns,
            derived_columns,
            null_threshold,
            logger
        )
        # ------------------------------------------------------------------
        # LOAD
        # ------------------------------------------------------------------

    except Exception as err:
        logger.error("Pipeline execution failed.")
        logger.info("Updating failure details.")

        if stage_data:
            logger.info("Updating failure in stage log.")
            rh.update_stage(
                control_connection,
                stage_data,
                "Failed",
                None,
                None,
                str(err)
            )

        if control_connection:
            logger.info("Upading failure in run log.")
            rh.update_run(
                control_connection,
                run_data,
                "Failed",
                str(err)
            )
        raise

    finally:
        logger.info("Closing database connections")
        if control_connection:
            control_connection.close()
        if warehouse_connection:
            warehouse_connection.close()
        logger.info("Pipeline resources released")

def main() -> None:
    user_inputs = uih.parse_user_inputs()
    print(user_inputs)

    pipeline_name = user_inputs["pipeline_name"]
    dry_run = user_inputs["dry_run"]

    if not dry_run:
        run_pipeline(pipeline_name)

if __name__ == "__main__":
    main()