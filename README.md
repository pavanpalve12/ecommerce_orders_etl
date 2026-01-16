# Retail Sales ETL Pipeline

A production-style **batch ETL pipeline** built using **Python, Pandas, and SQLite**.

## Key Features
- Clear ETL stages: **Extract → Transform-1 → Transform-2 → Load**
- Structured **run-level and stage-level logging**
- Separate **control DB** and **warehouse DB**
- Validation after every stage
- Config-driven execution

## Scope
- CSV source data (~3 years, realistic sample data)
- Star-schema warehouse (facts & dimensions)
- Restartable and observable pipeline

## Design Philosophy
This repository focuses on building a **strong ETL foundation first**.  
Advanced strategies like incremental loads, retries, and SCDs are designed to be layered on top later.

## Tech Stack
- Python
- Pandas
- SQLite