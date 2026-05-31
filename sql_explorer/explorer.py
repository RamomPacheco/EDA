"""Explore SQL databases: tables, columns, data preview, and CSV export."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine


class SQLExplorer:
    """Unified interface to inspect and export data from SQL databases."""

    def __init__(self, connection_url: str, schema: str | None = None):
        self.connection_url = connection_url
        self.engine: Engine = create_engine(connection_url)
        self.schema = schema if schema is not None else self._default_schema()

    @classmethod
    def from_sqlite(cls, db_path: str | Path, schema: str | None = None) -> SQLExplorer:
        from sql_explorer.connections import ConnectionBuilder

        return cls(ConnectionBuilder.sqlite(db_path), schema=schema)

    def _default_schema(self) -> str | None:
        dialect = self.engine.dialect.name
        if dialect == "postgresql":
            return "public"
        if dialect == "mssql":
            return "dbo"
        return None

    def list_tables(self, schema: str | None = None) -> list[str]:
        """Return sorted table names."""
        inspector = inspect(self.engine)
        schema_name = schema if schema is not None else self.schema
        return sorted(inspector.get_table_names(schema=schema_name))

    def list_columns(
        self,
        table: str,
        schema: str | None = None,
        as_dataframe: bool = True,
    ) -> pd.DataFrame | list[dict[str, Any]]:
        """Return column metadata for a table."""
        inspector = inspect(self.engine)
        schema_name = schema if schema is not None else self.schema
        columns = inspector.get_columns(table, schema=schema_name)
        if as_dataframe:
            return pd.DataFrame(columns)
        return columns

    def column_names(self, table: str, schema: str | None = None) -> list[str]:
        """Return only column names for a table."""
        columns = self.list_columns(table, schema=schema, as_dataframe=True)
        if isinstance(columns, pd.DataFrame):
            return columns["name"].tolist()
        return [column["name"] for column in columns]

    def count_rows(self, table: str, schema: str | None = None) -> int:
        """Return row count for a table."""
        schema_name = schema if schema is not None else self.schema
        table_ref = self._table_reference(table, schema_name)
        query = text(f"SELECT COUNT(*) FROM {table_ref}")
        with self.engine.connect() as connection:
            return int(connection.execute(query).scalar_one())

    def preview(
        self,
        table: str,
        limit: int = 10,
        schema: str | None = None,
    ) -> pd.DataFrame:
        """Return the first rows of a table."""
        schema_name = schema if schema is not None else self.schema
        return pd.read_sql_table(
            table,
            self.engine,
            schema=schema_name,
        ).head(limit)

    def read_table(self, table: str, schema: str | None = None) -> pd.DataFrame:
        """Load the full contents of a table."""
        schema_name = schema if schema is not None else self.schema
        return pd.read_sql_table(table, self.engine, schema=schema_name)

    def query(self, sql: str, params: dict[str, Any] | None = None) -> pd.DataFrame:
        """Run a custom SQL query and return a DataFrame."""
        with self.engine.connect() as connection:
            return pd.read_sql(text(sql), connection, params=params or {})

    def describe(self, schema: str | None = None) -> pd.DataFrame:
        """Summarize all tables: columns and row counts."""
        schema_name = schema if schema is not None else self.schema
        summary_rows: list[dict[str, Any]] = []
        for table in self.list_tables(schema=schema_name):
            columns = self.column_names(table, schema=schema_name)
            summary_rows.append(
                {
                    "table": table,
                    "column_count": len(columns),
                    "columns": ", ".join(columns),
                    "row_count": self.count_rows(table, schema=schema_name),
                }
            )
        return pd.DataFrame(summary_rows)

    def to_csv(
        self,
        table: str,
        output_path: str | Path,
        schema: str | None = None,
        index: bool = False,
        encoding: str = "utf-8",
    ) -> Path:
        """Export one table to CSV."""
        dataframe = self.read_table(table, schema=schema)
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        dataframe.to_csv(path, index=index, encoding=encoding)
        return path

    def export_all_to_csv(
        self,
        output_dir: str | Path,
        schema: str | None = None,
        index: bool = False,
        encoding: str = "utf-8",
    ) -> dict[str, Path]:
        """Export every table in the database to individual CSV files."""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        schema_name = schema if schema is not None else self.schema
        exported: dict[str, Path] = {}
        for table in self.list_tables(schema=schema_name):
            file_path = output_path / f"{table}.csv"
            self.to_csv(
                table,
                file_path,
                schema=schema_name,
                index=index,
                encoding=encoding,
            )
            exported[table] = file_path
        return exported

    def print_overview(self, schema: str | None = None) -> None:
        """Print a readable database overview in the terminal."""
        schema_name = schema if schema is not None else self.schema
        dialect = self.engine.dialect.name
        print(f"Engine: {dialect}")
        if schema_name:
            print(f"Schema: {schema_name}")
        print("-" * 60)
        for table in self.list_tables(schema=schema_name):
            columns = self.column_names(table, schema=schema_name)
            rows = self.count_rows(table, schema=schema_name)
            print(f"\n[{table}] ({rows} rows)")
            for column in columns:
                print(f"  - {column}")

    def close(self) -> None:
        """Release database connections."""
        self.engine.dispose()

    def __enter__(self) -> SQLExplorer:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    @staticmethod
    def _table_reference(table: str, schema: str | None) -> str:
        if schema:
            return f'"{schema}"."{table}"'
        return f'"{table}"'
