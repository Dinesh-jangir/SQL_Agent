"""PostgreSQL connection and schema inspection helpers."""

from __future__ import annotations

import os
from collections.abc import Mapping

import psycopg2
from dotenv import load_dotenv
from psycopg2 import sql


class DatabaseUtils:
    def __init__(
        self,
        db_config: str | Mapping[str, object] | None = None,
        *,
        sslmode: str | None = None,
    ) -> None:
        load_dotenv()

        if isinstance(db_config, Mapping):
            connection_options = dict(db_config)
        else:
            database_url = (
                db_config
                or os.getenv("DATABASE_URL")
                or os.getenv("DatabaseURL")
            )
            if not database_url:
                raise ValueError(
                    "Set DATABASE_URL in your environment or .env file, "
                    "or pass a PostgreSQL connection URL."
                )
            if database_url.startswith("postgres://"):
                database_url = database_url.replace(
                    "postgres://", "postgresql://", 1
                )
            connection_options = {"dsn": database_url}

        connection_options.setdefault("connect_timeout", 15)
        connection_options.setdefault("sslmode", sslmode or "require")
        self.connection = psycopg2.connect(**connection_options)

    def schema_details(
        self,
        schema_name: str = "public",
        sample_rows: int = 5,
    ) -> str:
        if sample_rows < 0:
            raise ValueError("sample_rows must be zero or greater")

        lines = [f"Database schema: {schema_name}"]

        with self.connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = %s AND table_type = 'BASE TABLE'
                ORDER BY table_name
                """,
                (schema_name,),
            )
            table_names = [row[0] for row in cursor.fetchall()]

            for table_name in table_names:
                lines.append(f"\nTable: {table_name}")
                cursor.execute(
                    """
                    SELECT column_name, data_type
                    FROM information_schema.columns
                    WHERE table_schema = %s AND table_name = %s
                    ORDER BY ordinal_position
                    """,
                    (schema_name, table_name),
                )
                columns = cursor.fetchall()
                lines.append("Columns:")
                lines.extend(
                    f"  {column_name}: {data_type}"
                    for column_name, data_type in columns
                )

                lines.append(f"Sample data (up to {sample_rows} rows):")
                cursor.execute(
                    sql.SQL("SELECT * FROM {}.{} LIMIT %s").format(
                        sql.Identifier(schema_name),
                        sql.Identifier(table_name),
                    ),
                    (sample_rows,),
                )
                lines.extend(f"  {row!r}" for row in cursor.fetchall())

        return "\n".join(lines)

    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> DatabaseUtils:
        return self

    def __exit__(
        self,
        _exc_type: object,
        _exc_value: object,
        _traceback: object,
    ) -> None:
        self.close()


if __name__ == "__main__":
    with DatabaseUtils() as database:
        print(database.schema_details())



result = obj.schema_details("public")

with open("schema_info.txt", "w") as file:
    file.write(result)

