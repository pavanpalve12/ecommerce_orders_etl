from typing import List
import pandas as pd


def validate_expected_columns(
        data: pd.DataFrame,
        expected_columns: List[str]
) -> None:
    """
    Purpose: Validate that extracted data schema matches expected schema.

    :param data: Extracted DataFrame
    :param expected_columns: List of expected column names
    :return: None
    """
    read_columns = sorted(list(data.columns))
    expected_columns_sorted = sorted(expected_columns)

    if expected_columns_sorted != read_columns:
        raise ValueError(
            "Schema mismatch detected.\n"
            f"Expected: {expected_columns_sorted}\n"
            f"Read: {read_columns}"
        )


def validate_data_is_not_empty(data: pd.DataFrame) -> None:
    """
    Purpose: Ensure extracted data is not empty.

    :param data: Extracted DataFrame
    :return: None
    """
    if data.empty:
        raise ValueError("Data read from source is empty.")


def validate_column_wise_nulls(
        data: pd.DataFrame,
        null_threshold: float
) -> None:
    """
    Purpose: Validate column-wise null percentage against threshold.

    :param data: Extracted DataFrame
    :param null_threshold: Maximum allowed null percentage per column
    :return: None
    """
    nulls_pct = data.isna().mean() * 100

    for col, pct in nulls_pct.items():
        if pct > null_threshold:
            raise ValueError(
                f"Column {col} has {pct:,.2f}% null values."
                f"Null distribution: \n{nulls_pct}"
            )


def validate_duplicate_rows(data: pd.DataFrame) -> None:
    """
    Purpose: Detect duplicate rows in extracted data.

    :param data: Extracted DataFrame
    :return: None
    """
    duplicates = data.duplicated(keep=False)
    if duplicates.any():
        dups_count = duplicates.sum()
        sample_dups = data.loc[duplicates].head(5)
        raise ValueError(
            "Duplicate rows found in source data."
            f"Duplicate Row Count: {dups_count}"
            f"Duplicate Row Sample: \n{sample_dups}"
        )


def validate_primary_key(
        data: pd.DataFrame,
        primary_key: List[str]
) -> None:
    """
    Purpose: Validate primary key columns for nulls and duplicates.

    :param data: Extracted DataFrame
    :param primary_key: List of primary key column names
    :return: None
    """
    nulls_on_pk = data[primary_key].isna()
    nulls_count = nulls_on_pk.sum()
    if nulls_on_pk.any():
        raise ValueError(
            f"{nulls_count} Null values found in primary key column[s]."
        )

    dups_on_pk = data.duplicated(subset=primary_key, keep=False)
    dup_count = dups_on_pk.sum()
    if dup_count > 0:
        raise ValueError(
            f"{dup_count} Duplicate values found in primary key column[s]."
        )
