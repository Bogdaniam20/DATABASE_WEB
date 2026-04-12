"""
Экспорт PostgreSQL -> промежуточные JSON (без berkeleydb). Работает на Windows.

Создаёт berkeleydb_export/staging/*.staging.json с теми же ключами/значениями (base64),
что и у готовых .db. Эти файлы переносите на Linux и выполните:
  python scripts/staging_to_berkeleydb.py --input-dir berkeleydb_export/staging --output-dir berkeleydb_export
"""

from __future__ import annotations

import argparse
import base64
import json
import sys
from pathlib import Path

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

STAGING_VERSION = 1


def export_table_staging(conn, schema: str, table: str, out_path: Path) -> int:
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
    rows_out: list[dict[str, str]] = []
    with conn.cursor() as cur:
        cur.execute(select_stmt)
        for row in cur.fetchall():
            row_dict = row_to_dict(columns, row)
            key_b = build_key_bytes(pk_columns, row_dict)
            val_b = build_value_bytes(row_dict)
            rows_out.append(
                {
                    "key_b64": base64.standard_b64encode(key_b).decode("ascii"),
                    "value_b64": base64.standard_b64encode(val_b).decode("ascii"),
                }
            )

    payload = {
        "format": "bdb-staging",
        "version": STAGING_VERSION,
        "schema": schema,
        "table": table,
        "pk_columns": pk_columns,
        "columns": columns,
        "rows": rows_out,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return len(rows_out)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="PostgreSQL -> промежуточные JSON для Berkeley DB на Linux.",
    )
    parser.add_argument("--schema", default=settings.db_schema, help="Схема таблиц.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=_ROOT / "berkeleydb_export" / "staging",
        help="Каталог для *.staging.json",
    )
    args = parser.parse_args()
    schema = (args.schema or "public").strip()
    out_dir: Path = args.output_dir

    print(f"Схема: {schema}, вывод: {out_dir.resolve()}")

    with get_connection() as conn:
        tables = fetch_tables(conn, schema)
        if not tables:
            print("Таблицы не найдены.", file=sys.stderr)
            raise SystemExit(2)

        total = 0
        for table in tables:
            fname = safe_db_filename(table) + ".staging.json"
            path = out_dir / fname
            n = export_table_staging(conn, schema, table, path)
            total += n
            print(f"  {table} -> {fname} ({n} записей)")

    print(
        "Готово. Скопируйте каталог staging на Linux и выполните:\n"
        "  python scripts/staging_to_berkeleydb.py "
        f"--input-dir {out_dir.as_posix()} --output-dir berkeleydb_export",
    )


if __name__ == "__main__":
    main()
