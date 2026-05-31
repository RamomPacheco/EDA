"""Connection string builders for common SQL databases."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import quote_plus


class ConnectionBuilder:
    """Build SQLAlchemy connection URLs for popular database engines."""

    @staticmethod
    def sqlite(db_path: str | Path) -> str:
        path = Path(db_path).resolve().as_posix()
        return f"sqlite:///{path}"

    @staticmethod
    def postgresql(
        host: str,
        database: str,
        user: str,
        password: str,
        port: int = 5432,
        sslmode: str | None = None,
    ) -> str:
        user_q = quote_plus(user)
        password_q = quote_plus(password)
        url = f"postgresql+psycopg2://{user_q}:{password_q}@{host}:{port}/{database}"
        if sslmode:
            url = f"{url}?sslmode={sslmode}"
        return url

    @staticmethod
    def mysql(
        host: str,
        database: str,
        user: str,
        password: str,
        port: int = 3306,
    ) -> str:
        user_q = quote_plus(user)
        password_q = quote_plus(password)
        return f"mysql+pymysql://{user_q}:{password_q}@{host}:{port}/{database}"

    @staticmethod
    def sqlserver(
        host: str,
        database: str,
        user: str,
        password: str,
        port: int = 1433,
        driver: str = "ODBC Driver 18 for SQL Server",
    ) -> str:
        user_q = quote_plus(user)
        password_q = quote_plus(password)
        driver_q = quote_plus(driver)
        return (
            f"mssql+pyodbc://{user_q}:{password_q}@{host}:{port}/{database}"
            f"?driver={driver_q}&TrustServerCertificate=yes"
        )

    @staticmethod
    def oracle(
        host: str,
        service_name: str,
        user: str,
        password: str,
        port: int = 1521,
    ) -> str:
        user_q = quote_plus(user)
        password_q = quote_plus(password)
        dsn = quote_plus(f"{host}:{port}/?service_name={service_name}")
        return f"oracle+oracledb://{user_q}:{password_q}@{dsn}"

    @staticmethod
    def aws_rds_postgresql(
        endpoint: str,
        database: str,
        user: str,
        password: str,
        port: int = 5432,
    ) -> str:
        """Amazon RDS PostgreSQL (same driver as PostgreSQL)."""
        return ConnectionBuilder.postgresql(
            host=endpoint,
            database=database,
            user=user,
            password=password,
            port=port,
            sslmode="require",
        )

    @staticmethod
    def aws_rds_mysql(
        endpoint: str,
        database: str,
        user: str,
        password: str,
        port: int = 3306,
    ) -> str:
        """Amazon RDS MySQL (same driver as MySQL)."""
        return ConnectionBuilder.mysql(
            host=endpoint,
            database=database,
            user=user,
            password=password,
            port=port,
        )
