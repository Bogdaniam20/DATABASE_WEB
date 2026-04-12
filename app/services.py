import csv
import json
import os
import re
import shutil
import subprocess
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from psycopg2 import sql

from app.config import settings
from app.database import get_cursor
from app.schemas import FilterCondition, FilterRowsRequest

IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*$")
READONLY_SQL_RE = re.compile(r"^\s*(select|with|show|explain)\b", re.IGNORECASE | re.DOTALL)
SQL_SELECT_END_RE = re.compile(r";\s*$")


def ensure_directory(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def is_valid_identifier(name: str) -> bool:
    return bool(IDENTIFIER_RE.fullmatch(name or ""))


def ensure_valid_identifier(name: str, what: str = "identifier") -> None:
    if not is_valid_identifier(name):
        raise ValueError(f"Invalid {what}: {name}")


def resolve_pg_dump_path() -> str:
    configured = (settings.pg_dump_path or "").strip()
    if configured:
        configured_path = Path(configured)
        if configured_path.exists():
            return str(configured_path)
        found = shutil.which(configured)
        if found:
            return found

    if Path("C:/Program Files/PostgreSQL").exists():
        candidates = sorted(
            Path("C:/Program Files/PostgreSQL").glob("*/bin/pg_dump.exe"),
            reverse=True,
        )
        if candidates:
            return str(candidates[0])

    if Path("C:/Program Files (x86)/PostgreSQL").exists():
        candidates = sorted(
            Path("C:/Program Files (x86)/PostgreSQL").glob("*/bin/pg_dump.exe"),
            reverse=True,
        )
        if candidates:
            return str(candidates[0])

    raise RuntimeError(
        "pg_dump executable was not found. Set PG_DUMP_PATH in .env "
        "(example: C:/Program Files/PostgreSQL/17/bin/pg_dump.exe)."
    )


def normalize_value(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: normalize_value(v) for k, v in value.items()}
    if isinstance(value, list):
        return [normalize_value(item) for item in value]
    return value


def normalize_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [normalize_value(row) for row in rows]


def sanitize_readonly_sql(query: str) -> str:
    cleaned = (query or "").strip()
    if not cleaned:
        raise ValueError("SQL query must not be empty.")
    if not READONLY_SQL_RE.match(cleaned):
        raise ValueError("Only read-only SQL queries are allowed.")
    # Allow a trailing semicolon, but block multiple statements.
    without_tail_semicolon = SQL_SELECT_END_RE.sub("", cleaned).strip()
    if ";" in without_tail_semicolon:
        raise ValueError("Multiple SQL statements are not allowed.")
    return cleaned


def quote_table(table_name: str) -> sql.Composed:
    ensure_valid_identifier(table_name, "table name")
    ensure_valid_identifier(settings.db_schema, "schema")
    return sql.SQL("{}.{}").format(
        sql.Identifier(settings.db_schema),
        sql.Identifier(table_name),
    )


def get_tables() -> list[str]:
    with get_cursor() as cursor:
        cursor.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = %s
              AND table_type = 'BASE TABLE'
            ORDER BY table_name
            """,
            (settings.db_schema,),
        )
        return [row["table_name"] for row in cursor.fetchall()]


def get_table_columns(table_name: str) -> list[dict[str, Any]]:
    ensure_valid_identifier(table_name, "table name")
    with get_cursor() as cursor:
        cursor.execute(
            """
            SELECT
                c.column_name,
                c.data_type,
                c.is_nullable,
                c.column_default,
                EXISTS (
                    SELECT 1
                    FROM information_schema.table_constraints tc
                    JOIN information_schema.key_column_usage kcu
                      ON tc.constraint_name = kcu.constraint_name
                     AND tc.table_schema = kcu.table_schema
                    WHERE tc.table_schema = c.table_schema
                      AND tc.table_name = c.table_name
                      AND tc.constraint_type = 'PRIMARY KEY'
                      AND kcu.column_name = c.column_name
                ) AS is_primary
            FROM information_schema.columns c
            WHERE c.table_schema = %s
              AND c.table_name = %s
            ORDER BY c.ordinal_position
            """,
            (settings.db_schema, table_name),
        )
        return normalize_rows(cursor.fetchall())


def get_primary_keys(table_name: str) -> list[str]:
    ensure_valid_identifier(table_name, "table name")
    with get_cursor() as cursor:
        cursor.execute(
            """
            SELECT kcu.column_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON tc.constraint_name = kcu.constraint_name
             AND tc.table_schema = kcu.table_schema
            WHERE tc.table_schema = %s
              AND tc.table_name = %s
              AND tc.constraint_type = 'PRIMARY KEY'
            ORDER BY kcu.ordinal_position
            """,
            (settings.db_schema, table_name),
        )
        return [row["column_name"] for row in cursor.fetchall()]


def get_foreign_keys(table_name: str) -> list[dict[str, Any]]:
    """Возвращает список FK: column_name, referenced_table, referenced_column."""
    ensure_valid_identifier(table_name, "table name")
    with get_cursor() as cursor:
        cursor.execute(
            """
            SELECT
                kcu.column_name,
                ccu.table_name AS referenced_table,
                ccu.column_name AS referenced_column
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON tc.constraint_name = kcu.constraint_name
             AND tc.table_schema = kcu.table_schema
            JOIN information_schema.constraint_column_usage ccu
              ON tc.constraint_name = ccu.constraint_name
             AND tc.table_schema = ccu.table_schema
            WHERE tc.table_schema = %s
              AND tc.table_name = %s
              AND tc.constraint_type = 'FOREIGN KEY'
            ORDER BY kcu.ordinal_position
            """,
            (settings.db_schema, table_name),
        )
        return normalize_rows(cursor.fetchall())


def get_column_options(
    table_name: str,
    column_name: str,
    referenced_table: str | None = None,
    referenced_column: str | None = None,
    limit: int = 500,
) -> list[dict[str, Any]]:
    """
    Возвращает опции для select: [{value, label}, ...].
    Для FK — из referenced_table, иначе DISTINCT из текущей таблицы.
    """
    ensure_valid_identifier(table_name, "table name")
    ensure_valid_identifier(column_name, "column name")
    if referenced_table:
        ensure_valid_identifier(referenced_table, "referenced table")
    if referenced_column:
        ensure_valid_identifier(referenced_column, "referenced column")

    src_table = referenced_table or table_name
    src_column = referenced_column or column_name
    ensure_valid_identifier(src_table, "source table")
    ensure_valid_identifier(src_column, "source column")

    with get_cursor() as cursor:
        quoted = quote_table(src_table)
        cursor.execute(
            sql.SQL("SELECT DISTINCT {} FROM {} ORDER BY 1 LIMIT %s").format(
                sql.Identifier(src_column),
                quoted,
            ),
            (limit,),
        )
        rows = cursor.fetchall()

    result: list[dict[str, Any]] = []
    for row in rows:
        val = row.get(src_column)
        if val is None:
            result.append({"value": "", "label": "(пусто)"})
        else:
            label = str(val)
            if len(label) > 80:
                label = label[:77] + "..."
            result.append({"value": str(val), "label": label})
    return result


def get_table_rows(
    table_name: str,
    filters: dict[str, Any] | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[dict[str, Any]]:
    ensure_valid_identifier(table_name, "table name")
    filters = filters or {}
    where_parts: list[sql.Composed] = []
    params: list[Any] = []

    for field, raw_value in filters.items():
        ensure_valid_identifier(field, "field")
        if raw_value is None or raw_value == "":
            continue
        # Range syntax: "10..50" or "..50" or "10.."
        if isinstance(raw_value, str) and ".." in raw_value:
            left, right = raw_value.split("..", 1)
            left = left.strip()
            right = right.strip()
            if left and right:
                where_parts.append(
                    sql.SQL("{} BETWEEN %s AND %s").format(sql.Identifier(field))
                )
                params.extend([left, right])
            elif left:
                where_parts.append(sql.SQL("{} >= %s").format(sql.Identifier(field)))
                params.append(left)
            elif right:
                where_parts.append(sql.SQL("{} <= %s").format(sql.Identifier(field)))
                params.append(right)
            continue

        # Default behavior for strings is ILIKE, others exact.
        if isinstance(raw_value, str):
            where_parts.append(sql.SQL("{} ILIKE %s").format(sql.Identifier(field)))
            params.append(f"%{raw_value.strip()}%")
        else:
            where_parts.append(sql.SQL("{} = %s").format(sql.Identifier(field)))
            params.append(raw_value)

    query = sql.SQL("SELECT * FROM {}").format(quote_table(table_name))
    if where_parts:
        query += sql.SQL(" WHERE ") + sql.SQL(" AND ").join(where_parts)
    query += sql.SQL(" LIMIT %s OFFSET %s")
    params.extend([limit, offset])

    with get_cursor() as cursor:
        cursor.execute(query, params)
        rows = cursor.fetchall()
    return normalize_rows(rows)


def _build_advanced_filters(filters: list[FilterCondition]) -> tuple[list[sql.Composed], list[Any]]:
    where_parts: list[sql.Composed] = []
    params: list[Any] = []
    op_map = {
        "eq": "=",
        "ne": "!=",
        "gt": ">",
        "gte": ">=",
        "lt": "<",
        "lte": "<=",
    }

    for item in filters:
        ensure_valid_identifier(item.field, "filter field")
        col = sql.Identifier(item.field)

        if item.op in op_map:
            where_parts.append(sql.SQL("{} " + op_map[item.op] + " %s").format(col))
            params.append(item.value)
        elif item.op == "contains":
            where_parts.append(sql.SQL("{} ILIKE %s").format(col))
            params.append(f"%{item.value}%")
        elif item.op == "startswith":
            where_parts.append(sql.SQL("{} ILIKE %s").format(col))
            params.append(f"{item.value}%")
        elif item.op == "endswith":
            where_parts.append(sql.SQL("{} ILIKE %s").format(col))
            params.append(f"%{item.value}")
        elif item.op == "between":
            where_parts.append(sql.SQL("{} BETWEEN %s AND %s").format(col))
            params.extend([item.value, item.value_to])
        elif item.op == "in":
            if not isinstance(item.value, list) or not item.value:
                raise ValueError("Operator 'in' expects non-empty list in value.")
            placeholders = sql.SQL(", ").join([sql.SQL("%s")] * len(item.value))
            where_parts.append(sql.SQL("{} IN ({})").format(col, placeholders))
            params.extend(item.value)
        else:
            raise ValueError(f"Unsupported operator: {item.op}")

    return where_parts, params


def filter_table_rows(table_name: str, request: FilterRowsRequest) -> list[dict[str, Any]]:
    ensure_valid_identifier(table_name, "table name")
    where_parts, params = _build_advanced_filters(request.filters)

    query = sql.SQL("SELECT * FROM {}").format(quote_table(table_name))
    if where_parts:
        query += sql.SQL(" WHERE ") + sql.SQL(" AND ").join(where_parts)

    if request.order_by:
        ensure_valid_identifier(request.order_by, "order_by")
        direction = sql.SQL("DESC") if request.order_dir.lower() == "desc" else sql.SQL("ASC")
        query += sql.SQL(" ORDER BY {} {}").format(sql.Identifier(request.order_by), direction)

    query += sql.SQL(" LIMIT %s OFFSET %s")
    params.extend([request.limit, request.offset])

    with get_cursor() as cursor:
        cursor.execute(query, params)
        rows = cursor.fetchall()
    return normalize_rows(rows)


def create_row(table_name: str, data: dict[str, Any]) -> dict[str, Any]:
    ensure_valid_identifier(table_name, "table name")
    if not data:
        raise ValueError("Payload 'data' must not be empty.")

    columns = []
    values = []
    for key, val in data.items():
        ensure_valid_identifier(key, "column")
        columns.append(sql.Identifier(key))
        values.append(val)

    placeholders = sql.SQL(", ").join([sql.SQL("%s")] * len(values))
    query = sql.SQL("INSERT INTO {} ({}) VALUES ({}) RETURNING *").format(
        quote_table(table_name),
        sql.SQL(", ").join(columns),
        placeholders,
    )

    with get_cursor(commit=True) as cursor:
        cursor.execute(query, values)
        row = cursor.fetchone()
    return normalize_value(row)


def update_row(table_name: str, pk: dict[str, Any], data: dict[str, Any]) -> dict[str, Any]:
    ensure_valid_identifier(table_name, "table name")
    if not pk:
        raise ValueError("Payload 'pk' must not be empty.")
    if not data:
        raise ValueError("Payload 'data' must not be empty.")

    set_parts: list[sql.Composed] = []
    where_parts: list[sql.Composed] = []
    params: list[Any] = []

    for key, val in data.items():
        ensure_valid_identifier(key, "column")
        set_parts.append(sql.SQL("{} = %s").format(sql.Identifier(key)))
        params.append(val)

    for key, val in pk.items():
        ensure_valid_identifier(key, "pk column")
        where_parts.append(sql.SQL("{} = %s").format(sql.Identifier(key)))
        params.append(val)

    query = sql.SQL("UPDATE {} SET {} WHERE {} RETURNING *").format(
        quote_table(table_name),
        sql.SQL(", ").join(set_parts),
        sql.SQL(" AND ").join(where_parts),
    )

    with get_cursor(commit=True) as cursor:
        cursor.execute(query, params)
        row = cursor.fetchone()
    if not row:
        raise LookupError("Row not found.")
    return normalize_value(row)


def delete_row(table_name: str, pk: dict[str, Any]) -> dict[str, Any]:
    ensure_valid_identifier(table_name, "table name")
    if not pk:
        raise ValueError("Payload 'pk' must not be empty.")

    where_parts: list[sql.Composed] = []
    params: list[Any] = []
    for key, val in pk.items():
        ensure_valid_identifier(key, "pk column")
        where_parts.append(sql.SQL("{} = %s").format(sql.Identifier(key)))
        params.append(val)

    query = sql.SQL("DELETE FROM {} WHERE {} RETURNING *").format(
        quote_table(table_name),
        sql.SQL(" AND ").join(where_parts),
    )

    with get_cursor(commit=True) as cursor:
        cursor.execute(query, params)
        row = cursor.fetchone()
    if not row:
        raise LookupError("Row not found.")
    return normalize_value(row)


def execute_readonly_query(raw_sql: str, params: list[Any] | None = None) -> tuple[list[str], list[dict[str, Any]]]:
    query = sanitize_readonly_sql(raw_sql)
    with get_cursor() as cursor:
        cursor.execute(query, params or [])
        rows = cursor.fetchall()
        columns = [desc.name for desc in cursor.description] if cursor.description else []
    return columns, normalize_rows(rows)


def save_rows_to_xlsx(columns: list[str], rows: list[dict[str, Any]], file_path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "result"
    ws.append(columns)
    for row in rows:
        ws.append([row.get(col) for col in columns])
    wb.save(file_path)


def save_rows_to_csv(columns: list[str], rows: list[dict[str, Any]], file_path: Path) -> None:
    with file_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def save_rows_to_json(rows: list[dict[str, Any]], file_path: Path) -> None:
    with file_path.open("w", encoding="utf-8") as file:
        json.dump(rows, file, ensure_ascii=False, indent=2)


def backup_table(table_name: str) -> Path:
    ensure_valid_identifier(table_name, "table name")
    columns, rows = execute_readonly_query(f"SELECT * FROM {settings.db_schema}.{table_name}")
    ensure_directory(settings.backup_dir)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = settings.backup_dir / f"table_{table_name}_{timestamp}.xlsx"
    save_rows_to_xlsx(columns, rows, file_path)
    return file_path


def backup_database() -> Path:
    ensure_directory(settings.backup_dir)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = settings.backup_dir / f"db_backup_{settings.db_name}_{timestamp}.sql"
    pg_dump_executable = resolve_pg_dump_path()
    host = settings.db_host
    if (host or "").lower() in ("localhost", "localhost."):
        host = "127.0.0.1"
    env = os.environ.copy()
    env.update({
        "PGHOST": host,
        "PGPORT": str(settings.db_port),
        "PGDATABASE": settings.db_name,
        "PGUSER": settings.db_user,
        "PGPASSWORD": settings.db_password,
    })
    command = [
        pg_dump_executable,
        "--schema",
        settings.db_schema,
        "--format",
        "plain",
        "--no-owner",
        "--no-privileges",
        "--file",
        str(file_path),
    ]
    process = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        check=False,
    )
    if process.returncode != 0:
        err_parts = []
        if process.stderr:
            err_parts.append(process.stderr.strip())
        if process.stdout:
            err_parts.append(process.stdout.strip())
        err_msg = " | ".join(err_parts) if err_parts else "unknown error"
        raise RuntimeError(f"pg_dump failed: {err_msg}")
    return file_path


def export_query_result(raw_sql: str, params: list[Any], file_format: str, filename_prefix: str) -> Path:
    columns, rows = execute_readonly_query(raw_sql, params)
    ensure_directory(settings.export_dir)
    safe_prefix = re.sub(r"[^A-Za-z0-9_-]+", "_", filename_prefix).strip("_") or "query_result"
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    extension = file_format.lower()
    file_path = settings.export_dir / f"{safe_prefix}_{timestamp}.{extension}"

    if extension == "xlsx":
        save_rows_to_xlsx(columns, rows, file_path)
    elif extension == "csv":
        save_rows_to_csv(columns, rows, file_path)
    elif extension == "json":
        save_rows_to_json(rows, file_path)
    else:
        raise ValueError(f"Unsupported file format: {file_format}")

    return file_path
