"""Общая логика экспорта PostgreSQL -> Berkeley DB (ключи/значения, запросы к information_schema)."""

from __future__ import annotations

import json
import re
from datetime import date, datetime, time
from decimal import Decimal

from psycopg2 import sql

SAFE_FILE_RE = re.compile(r"[^A-Za-z0-9._\-]")


def safe_db_filename(table_name: str) -> str:
    cleaned = SAFE_FILE_RE.sub("_", table_name.strip())
    return cleaned or "table"


def normalize_value(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if isinstance(value, bytes):
        return value.hex()
    if isinstance(value, dict):
        return {k: normalize_value(v) for k, v in value.items()}
    if isinstance(value, list):
        return [normalize_value(item) for item in value]
    return value


def fetch_tables(conn, schema: str) -> list[str]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = %s
              AND table_type = 'BASE TABLE'
            ORDER BY table_name
            """,
            (schema,),
        )
        return [r[0] for r in cur.fetchall()]


def fetch_column_names(conn, schema: str, table: str) -> list[str]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = %s
              AND table_name = %s
            ORDER BY ordinal_position
            """,
            (schema, table),
        )
        return [r[0] for r in cur.fetchall()]


def fetch_primary_key_columns(conn, schema: str, table: str) -> list[str]:
    with conn.cursor() as cur:
        cur.execute(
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
            (schema, table),
        )
        return [r[0] for r in cur.fetchall()]


def row_to_dict(columns: list[str], row: tuple) -> dict:
    return {columns[i]: row[i] for i in range(len(columns))}


def build_key_bytes(pk_columns: list[str], row_dict: dict) -> bytes:
    if not pk_columns:
        raise ValueError("нет столбцов PK")
    if len(pk_columns) == 1:
        key_payload = normalize_value(row_dict[pk_columns[0]])
    else:
        key_payload = [normalize_value(row_dict[c]) for c in pk_columns]
    return json.dumps(key_payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def build_value_bytes(row_dict: dict) -> bytes:
    normalized = {k: normalize_value(v) for k, v in row_dict.items()}
    return json.dumps(normalized, ensure_ascii=False, sort_keys=True).encode("utf-8")


def select_all_statement(schema: str, columns: list[str], table: str) -> sql.Composed:
    quoted = sql.SQL("{}.{}").format(sql.Identifier(schema), sql.Identifier(table))
    return sql.SQL("SELECT {} FROM {}").format(
        sql.SQL(", ").join(sql.Identifier(c) for c in columns),
        quoted,
    )
