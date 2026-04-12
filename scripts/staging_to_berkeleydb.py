"""
Сборка файлов Berkeley DB из промежуточных JSON (созданных pg_export_staging.py).

Требует: pip install berkeleydb, системный libdb-dev (Linux).

Запуск на Linux из корня проекта:
  python scripts/staging_to_berkeleydb.py \\
    --input-dir berkeleydb_export/staging \\
    --output-dir berkeleydb_export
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

from app.bdb_export_common import safe_db_filename


def _import_db():
    try:
        from berkeleydb import db as bdb

        return bdb
    except ImportError as exc:
        print(
            "Нужен модуль berkeleydb: pip install berkeleydb\n"
            "На Debian/Ubuntu: sudo apt install libdb-dev\n"
            f"Ошибка: {exc}",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc


def build_one_db(bdb, staging_path: Path, out_path: Path) -> int:
    data = json.loads(staging_path.read_text(encoding="utf-8"))
    if data.get("format") != "bdb-staging":
        raise ValueError(f"Неизвестный формат: {staging_path}")
    rows = data.get("rows") or []
    if out_path.exists():
        out_path.unlink()
    db_file = bdb.DB()
    db_file.open(str(out_path), dbtype=bdb.DB_HASH, flags=bdb.DB_CREATE)
    for item in rows:
        key_b = base64.standard_b64decode(item["key_b64"])
        val_b = base64.standard_b64decode(item["value_b64"])
        db_file.put(key_b, val_b)
    db_file.sync()
    db_file.close()
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="staging JSON -> файлы Berkeley DB .db")
    parser.add_argument(
        "--input-dir",
        type=Path,
        required=True,
        help="Каталог с *.staging.json",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=_ROOT / "berkeleydb_export",
        help="Куда положить *.db",
    )
    args = parser.parse_args()
    inp: Path = args.input_dir
    out: Path = args.output_dir

    if not inp.is_dir():
        print(f"Нет каталога: {inp}", file=sys.stderr)
        raise SystemExit(2)

    bdb = _import_db()
    out.mkdir(parents=True, exist_ok=True)

    files = sorted(inp.glob("*.staging.json"))
    if not files:
        print(f"В {inp} нет *.staging.json", file=sys.stderr)
        raise SystemExit(2)

    total = 0
    for staging_path in files:
        table_part = staging_path.name[: -len(".staging.json")]
        db_name = safe_db_filename(table_part) + ".db"
        out_path = out / db_name
        n = build_one_db(bdb, staging_path, out_path)
        total += n
        print(f"  {staging_path.name} -> {db_name} ({n} записей)")

    print(f"Готово. Всего записей: {total}. Просмотр: db_dump -p {out}/*.db")


if __name__ == "__main__":
    main()
