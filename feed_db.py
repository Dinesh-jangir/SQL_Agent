"""Load the project CSV datasets into the configured PostgreSQL database."""

from __future__ import annotations

import argparse
import csv
import os
from dataclasses import dataclass
from datetime import date, time
from decimal import Decimal
from pathlib import Path
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from psycopg2.extensions import cursor as Cursor


@dataclass(frozen=True)
class TableSpec:
    columns: tuple[str, ...]
    types: dict[str, str]
    primary_key: str
    converters: dict[str, Callable[[str], object]]


TABLES = {
    "users": TableSpec(
        columns=("user_id", "name", "email", "phone", "city", "signup_date", "user_type"),
        types={
            "user_id": "TEXT",
            "name": "TEXT",
            "email": "TEXT",
            "phone": "TEXT",
            "city": "TEXT",
            "signup_date": "DATE",
            "user_type": "TEXT",
        },
        primary_key="user_id",
        converters={"signup_date": date.fromisoformat},
    ),
    "vehicles": TableSpec(
        columns=(
            "vehicle_id", "driver_id", "make", "model", "vehicle_type",
            "registration_number", "manufacturing_year", "capacity", "status",
        ),
        types={
            "vehicle_id": "TEXT",
            "driver_id": "TEXT",
            "make": "TEXT",
            "model": "TEXT",
            "vehicle_type": "TEXT",
            "registration_number": "TEXT",
            "manufacturing_year": "INTEGER",
            "capacity": "INTEGER",
            "status": "TEXT",
        },
        primary_key="vehicle_id",
        converters={"manufacturing_year": int, "capacity": int},
    ),
    "rides": TableSpec(
        columns=(
            "ride_id", "rider_id", "driver_id", "vehicle_id", "city",
            "pickup_location", "dropoff_location", "ride_date", "ride_time",
            "distance_km", "duration_minutes", "fare_amount", "ride_status",
        ),
        types={
            "ride_id": "TEXT",
            "rider_id": "TEXT",
            "driver_id": "TEXT",
            "vehicle_id": "TEXT",
            "city": "TEXT",
            "pickup_location": "TEXT",
            "dropoff_location": "TEXT",
            "ride_date": "DATE",
            "ride_time": "TIME",
            "distance_km": "NUMERIC",
            "duration_minutes": "INTEGER",
            "fare_amount": "NUMERIC",
            "ride_status": "TEXT",
        },
        primary_key="ride_id",
        converters={
            "ride_date": date.fromisoformat,
            "ride_time": time.fromisoformat,
            "distance_km": Decimal,
            "duration_minutes": int,
            "fare_amount": Decimal,
        },
    ),
    "ratings": TableSpec(
        columns=(
            "rating_id", "ride_id", "rider_id", "driver_id",
            "rating", "review", "rating_date",
        ),
        types={
            "rating_id": "TEXT",
            "ride_id": "TEXT",
            "rider_id": "TEXT",
            "driver_id": "TEXT",
            "rating": "INTEGER",
            "review": "TEXT",
            "rating_date": "DATE",
        },
        primary_key="rating_id",
        converters={"rating": int, "rating_date": date.fromisoformat},
    ),
    "payments": TableSpec(
        columns=(
            "payment_id", "ride_id", "user_id", "amount", "payment_method",
            "payment_status", "payment_date", "transaction_reference",
        ),
        types={
            "payment_id": "TEXT",
            "ride_id": "TEXT",
            "user_id": "TEXT",
            "amount": "NUMERIC",
            "payment_method": "TEXT",
            "payment_status": "TEXT",
            "payment_date": "DATE",
            "transaction_reference": "TEXT",
        },
        primary_key="payment_id",
        converters={"amount": Decimal, "payment_date": date.fromisoformat},
    ),
}


def read_csv(path: Path, spec: TableSpec) -> list[tuple[object, ...]]:
    if not path.is_file():
        raise FileNotFoundError(f"CSV file not found: {path}")

    with path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        if reader.fieldnames is None or set(reader.fieldnames) != set(spec.columns):
            raise ValueError(
                f"{path} has unexpected columns. Expected: {', '.join(spec.columns)}"
            )

        records = []
        for line_number, row in enumerate(reader, start=2):
            if None in row:
                raise ValueError(f"{path}:{line_number} has more fields than its header")
            try:
                records.append(
                    tuple(
                        spec.converters[column](value)
                        if value and column in spec.converters
                        else value or None
                        for column in spec.columns
                        for value in (row[column],)
                    )
                )
            except (TypeError, ValueError) as error:
                raise ValueError(
                    f"Invalid value in {path} on line {line_number}: {error}"
                ) from error

    return records


def create_table(cursor: Cursor, table: str, spec: TableSpec) -> None:
    from psycopg2 import sql

    definitions = [
        sql.SQL("{} {}").format(sql.Identifier(column), sql.SQL(spec.types[column]))
        for column in spec.columns
    ]
    definitions.append(
        sql.SQL("PRIMARY KEY ({})").format(sql.Identifier(spec.primary_key))
    )
    cursor.execute(
        sql.SQL("CREATE TABLE IF NOT EXISTS {} ({})").format(
            sql.Identifier(table), sql.SQL(", ").join(definitions)
        )
    )


def upload(data_dir: Path, database_url: str) -> dict[str, int]:
    import psycopg2
    from psycopg2 import sql

    records_by_table = {
        table: read_csv(data_dir / f"{table}.csv", spec)
        for table, spec in TABLES.items()
    }

    inserted_by_table = {}
    connection = psycopg2.connect(
        database_url, sslmode="require", connect_timeout=15
    )
    try:
        with connection:
            with connection.cursor() as cursor:
                for table, spec in TABLES.items():
                    cursor.execute(
                        sql.SQL("DROP TABLE IF EXISTS {}").format(
                            sql.Identifier(table)
                        )
                    )
                    create_table(cursor, table, spec)
                    column_sql = sql.SQL(", ").join(
                        sql.Identifier(column) for column in spec.columns
                    )
                    placeholders = sql.SQL(", ").join(
                        sql.Placeholder() for _ in spec.columns
                    )
                    statement = sql.SQL(
                        "INSERT INTO {} ({}) VALUES ({})"
                    ).format(
                        sql.Identifier(table),
                        column_sql,
                        placeholders,
                    )
                    records = records_by_table[table]
                    if records:
                        cursor.executemany(statement, records)
                    inserted_by_table[table] = len(records)
    finally:
        connection.close()

    return inserted_by_table


def main() -> None:
    from dotenv import load_dotenv

    parser = argparse.ArgumentParser(
        description="Upload the CSV files in data/ to a Render PostgreSQL database."
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "data",
        help="Directory containing users.csv, vehicles.csv, rides.csv, ratings.csv, and payments.csv",
    )
    args = parser.parse_args()

    load_dotenv()
    database_url = os.environ.get("DATABASE_URL") or os.environ.get("DatabaseURL")
    if not database_url:
        parser.error("Set DATABASE_URL (or DatabaseURL) to your PostgreSQL connection URL.")
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)

    inserted_by_table = upload(args.data_dir, database_url)
    for table, inserted_count in inserted_by_table.items():
        print(f"{table}: inserted {inserted_count} new rows")


if __name__ == "__main__":
    main()

