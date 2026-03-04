import json
import re
from pathlib import Path

DEFAULT_SPECIAL_QUERIES = [
    {
        "id": "avg-repair-by-car-type",
        "title": "Средняя стоимость ремонта по типам (ID авто < 20, среднее > 500)",
        "sql": """
            SELECT car.type,
                   AVG(car_service.sum_repair) AS average_cost
            FROM carshop.car
            INNER JOIN carshop.car_service
                ON car.car_service_id = car_service.id
            WHERE car.id IN (
                SELECT car.id
                FROM carshop.car
                WHERE car.id < 20
            )
            GROUP BY car.type
            HAVING AVG(car_service.sum_repair) > 500
        """,
    },
    {
        "id": "repair-costs-union",
        "title": "Стоимость ремонтов за 2023-2026 + все записи 2025 года",
        "sql": """
            SELECT recording_date, sum_repair
            FROM carshop.car_service
            WHERE recording_date BETWEEN '2023-10-31' AND '2026-10-31'
            UNION ALL
            SELECT recording_date, sum_repair
            FROM carshop.car_service
            WHERE recording_date::text LIKE '2025%'
        """,
    },
    {
        "id": "top-5-clients-by-deals",
        "title": "Топ-5 клиентов по сумме сделок",
        "sql": """
            SELECT c.full_name,
                   SUM(d.sum_deal) AS total_sum
            FROM carshop.client AS c
            JOIN carshop.deal AS d
              ON c.deal_id = d.id
            GROUP BY c.full_name
            ORDER BY total_sum DESC
            LIMIT 5
        """,
    },
    {
        "id": "employees-above-average-salary",
        "title": "Сотрудники с зарплатой выше средней",
        "sql": """
            SELECT full_name,
                   salary,
                   service_id
            FROM carshop.employee
            WHERE salary > (
                SELECT AVG(salary)
                FROM carshop.employee
            )
            ORDER BY salary DESC
        """,
    },
    {
        "id": "payments-by-currency",
        "title": "Итоги платежей по валютам",
        "sql": """
            SELECT currency,
                   COUNT(*) AS payments_count,
                   SUM(COALESCE(sum_deal, 0)) AS related_deals_sum
            FROM carshop.payment
            LEFT JOIN carshop.deal
                   ON payment.id = deal.payment_id
            GROUP BY currency
            ORDER BY payments_count DESC
        """,
    },
]

CUSTOM_QUERIES_FILE = Path(__file__).resolve().parents[1] / "special_queries_custom.json"


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (value or "").strip().lower())
    slug = slug.strip("-")
    return slug or "special-query"


def _read_custom_queries() -> list[dict[str, str]]:
    if not CUSTOM_QUERIES_FILE.exists():
        return []
    raw = CUSTOM_QUERIES_FILE.read_text(encoding="utf-8").strip()
    if not raw:
        return []
    data = json.loads(raw)
    if not isinstance(data, list):
        raise ValueError("Custom special queries storage is corrupted.")
    cleaned: list[dict[str, str]] = []
    for item in data:
        if not isinstance(item, dict):
            continue
        query_id = str(item.get("id") or "").strip()
        title = str(item.get("title") or "").strip()
        sql = str(item.get("sql") or "").strip()
        if query_id and title and sql:
            cleaned.append({"id": query_id, "title": title, "sql": sql})
    return cleaned


def _write_custom_queries(items: list[dict[str, str]]) -> None:
    CUSTOM_QUERIES_FILE.parent.mkdir(parents=True, exist_ok=True)
    CUSTOM_QUERIES_FILE.write_text(
        json.dumps(items, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


CUSTOM_SPECIAL_QUERIES = _read_custom_queries()


def list_special_queries() -> list[dict[str, str]]:
    return [*DEFAULT_SPECIAL_QUERIES, *CUSTOM_SPECIAL_QUERIES]


def get_special_query(query_id: str) -> dict[str, str] | None:
    for item in list_special_queries():
        if item["id"] == query_id:
            return item
    return None


def is_default_special_query(query_id: str) -> bool:
    return any(item["id"] == query_id for item in DEFAULT_SPECIAL_QUERIES)


def add_special_query(title: str, raw_sql: str) -> dict[str, str]:
    normalized_title = (title or "").strip()
    normalized_sql = (raw_sql or "").strip()
    if not normalized_title:
        raise ValueError("Название специального запроса не должно быть пустым.")
    if not normalized_sql:
        raise ValueError("SQL специального запроса не должен быть пустым.")

    taken_ids = {item["id"] for item in list_special_queries()}
    base_id = _slugify(normalized_title)
    query_id = base_id
    suffix = 2
    while query_id in taken_ids:
        query_id = f"{base_id}-{suffix}"
        suffix += 1

    item = {"id": query_id, "title": normalized_title, "sql": normalized_sql}
    CUSTOM_SPECIAL_QUERIES.append(item)
    _write_custom_queries(CUSTOM_SPECIAL_QUERIES)
    return item


def delete_special_query(query_id: str) -> dict[str, str]:
    normalized_id = (query_id or "").strip()
    if not normalized_id:
        raise ValueError("Идентификатор специального запроса не должен быть пустым.")
    if is_default_special_query(normalized_id):
        raise ValueError("Встроенный специальный запрос нельзя удалить.")

    for index, item in enumerate(CUSTOM_SPECIAL_QUERIES):
        if item["id"] == normalized_id:
            removed = CUSTOM_SPECIAL_QUERIES.pop(index)
            _write_custom_queries(CUSTOM_SPECIAL_QUERIES)
            return removed

    raise LookupError(f"Специальный запрос не найден: {normalized_id}")
