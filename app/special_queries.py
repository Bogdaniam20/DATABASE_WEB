SPECIAL_QUERIES = [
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

SPECIAL_QUERIES_BY_ID = {item["id"]: item for item in SPECIAL_QUERIES}
