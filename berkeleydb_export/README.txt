Каталог для Berkeley DB.

1) staging/*.staging.json — промежуточные файлы (уже можно копировать на Linux).
   Создание на Windows:  python scripts/pg_export_staging.py

2) На Linux (после копирования проекта или папки staging + scripts + app):
   sudo apt install libdb-dev
   pip install berkeleydb psycopg2-binary pydantic-settings
   python scripts/staging_to_berkeleydb.py --input-dir berkeleydb_export/staging --output-dir berkeleydb_export

3) В каталоге berkeleydb_export появятся *.db. Просмотр: db_dump -p имя.db

4) Docker (если установлен): docker compose -f docker-compose.pg2bdb.yml run --rm pg2bdb
