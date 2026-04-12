"""
Конвертер PostgreSQL -> Berkeley DB (hash): одна таблица -> один файл *.db.

Ключ: первичный ключ строки (JSON UTF-8). Одна колонка — JSON-скаляр;
составной ключ — JSON-массив значений в порядке столбцов PK.

Значение: JSON-объект со всеми столбцами строки (типы приводятся как в API:
даты/datetime -> ISO, Decimal -> float).

Запуск из корня проекта:
  python scripts/pg_to_berkeleydb.py
  python scripts/pg_to_berkeleydb.py --schema public --output-dir ./bdb_out

Зависимость berkeleydb (pip install berkeleydb) требует установленного Oracle Berkeley DB
с заголовками db.h. На Windows: установите Berkeley DB с oracle.com, затем соберите
модуль с указанием пути (--berkeley-db=... при установке) или используйте WSL/Linux
и пакет libdb-dev + pip install berkeleydb.

Без berkeleydb на Windows: см. scripts/pg_export_staging.py и scripts/staging_to_berkeleydb.py.

Просмотр: db_dump -p имя_файла.db
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Корень проекта в PYTHONPATH при запуске python scripts/pg_to_berkeleydb.py
_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from app.bdb_export_common import (
    build_key_bytes,
    build_value_bytes,
    fetch_column_names,
    fetch_primary_key_columns,
    fetch_tables,
    row_to_dict,
    safe_db_filename,
    select_all_statement,
)
from app.config import settings
from app.database import get_connection


def _import_db():
    try:
        from berkeleydb import db as bdb

        return bdb
    except ImportError as exc:
        print(
            "Не удалось импортировать модуль berkeleydb.\n"
            "Установите Oracle Berkeley DB и выполните: pip install berkeleydb\n"
            "На Linux часто: sudo apt install libdb-dev && pip install berkeleydb\n"
            "Или на Windows сначала: python scripts/pg_export_staging.py\n"
            "затем на Linux: python scripts/staging_to_berkeleydb.py\n"
            f"Исходная ошибка: {exc}",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc


def export_table(
    bdb,
    conn,
    schema: str,
    table: str,
    out_path: Path,
) -> int:
    columns = fetch_column_names(conn, schema, table)
    pk_columns = fetch_primary_key_columns(conn, schema, table)
    if not pk_columns:
        print(f"  пропуск {schema}.{table}: нет первичного ключа", file=sys.stderr)
        return 0
    if not columns:
        print(f"  пропуск {schema}.{table}: нет столбцов", file=sys.stderr)
        return 0

    missing_pk = [c for c in pk_columns if c not in columns]
    if missing_pk:
        print(f"  пропуск {schema}.{table}: PK {missing_pk} не в списке столбцов", file=sys.stderr)
        return 0

    select_stmt = select_all_statement(schema, columns, table)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        out_path.unlink()

    db_file = bdb.DB()
    db_file.open(str(out_path), dbtype=bdb.DB_HASH, flags=bdb.DB_CREATE)

    count = 0
    with conn.cursor() as cur:
        cur.execute(select_stmt)
        for row in cur.fetchall():
            row_dict = row_to_dict(columns, row)
            key_b = build_key_bytes(pk_columns, row_dict)
            val_b = build_value_bytes(row_dict)
            db_file.put(key_b, val_b)
            count += 1

    db_file.sync()
    db_file.close()
    return count


def main() -> None:
    parser = argparse.ArgumentParser(
        description="PostgreSQL -> Berkeley DB (по одному файлу на таблицу).",
    )
    parser.add_argument(
        "--schema",
        default=settings.db_schema,
        help="Схема таблиц (по умолчанию из .env / DB_SCHEMA, в задании часто public).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=_ROOT / "berkeleydb_export",
        help="Каталог для *.db (по умолчанию ./berkeleydb_export).",
    )
    args = parser.parse_args()
    schema = (args.schema or "public").strip()

    bdb = _import_db()
    output_dir: Path = args.output_dir

    print(f"Схема: {schema}, каталог вывода: {output_dir.resolve()}")

    with get_connection() as conn:
        tables = fetch_tables(conn, schema)
        if not tables:
            print("Таблицы не найдены.", file=sys.stderr)
            raise SystemExit(2)

        total_rows = 0
        for table in tables:
            fname = safe_db_filename(table) + ".db"
            out_path = output_dir / fname
            n = export_table(bdb, conn, schema, table, out_path)
            total_rows += n
            print(f"  {table} -> {out_path.name} ({n} записей)")

    print(f"Готово. Всего записей: {total_rows}. Просмотр: db_dump -p <файл>.db")


if __name__ == "__main__":
    main()
