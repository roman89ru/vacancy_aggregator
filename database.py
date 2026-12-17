import sqlite3
import re

DB_NAME = "vacancies.db"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS vacancies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT,
                salary TEXT,
                link TEXT UNIQUE,
                source TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_vacancies_source ON vacancies(source)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_vacancies_title ON vacancies(title)")
        conn.commit()


def save_vacancies_bulk(records: list[tuple[dict, str]]) -> int:
    """Быстро сохраняет тысячи вакансий за одну транзакцию БД."""
    init_db()
    added_count = 0
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        for vac, source_name in records:
            cursor.execute("""
                INSERT OR IGNORE INTO vacancies (title, salary, link, source)
                VALUES (?, ?, ?, ?)
            """, (
                vac.get("название"),
                vac.get("зарплата"),
                vac.get("ссылка"),
                source_name
            ))
            if cursor.rowcount > 0:
                added_count += 1
        conn.commit()
    return added_count

def _extract_max_number(salary_str: str | None) -> int:
    if not salary_str:
        return 0
    nums = [int(n) for n in re.findall(r"\d+", str(salary_str))]
    return max(nums) if nums else 0

def get_vacancies(keyword: str = "", source: str = "all", min_salary: int = 0, only_with_salary: bool = False, sort_by: str = "newest", page: int = 1, page_size: int = 50) -> dict:
    init_db()
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        query = "SELECT id, title, salary, link, source, created_at FROM vacancies WHERE 1=1"
        params = []

        if keyword:
            query += " AND LOWER(title) LIKE LOWER(?)"
            params.append(f"%{keyword}%")

        if source and source != "all":
            query += " AND source = ?"
            params.append(source)

        query += " ORDER BY id DESC"
        cursor.execute(query, params)
        rows = [dict(row) for row in cursor.fetchall()]

    filtered = []
    for row in rows:
        sal = row.get("salary")
        num_sal = _extract_max_number(sal)
        has_sal = bool(sal and str(sal).strip() not in ("", "-", "None", "0") and num_sal > 0)
        
        if only_with_salary and not has_sal:
            continue
        if min_salary > 0 and num_sal < min_salary:
            continue
            
        row["_num_salary"] = num_sal
        row["_has_salary"] = has_sal
        filtered.append(row)

    # Применяем сортировку по зарплате (вакансии без зарплаты всегда уходят вниз)
    if sort_by == "salary_desc":
        filtered.sort(key=lambda x: (x["_has_salary"], x["_num_salary"]), reverse=True)
    elif sort_by == "salary_asc":
        filtered.sort(key=lambda x: (not x["_has_salary"], x["_num_salary"]))

    total = len(filtered)
    start = (page - 1) * page_size
    end = start + page_size

    # Убираем служебные поля перед отправкой на сайт
    page_items = []
    for item in filtered[start:end]:
        item.pop("_num_salary", None)
        item.pop("_has_salary", None)
        page_items.append(item)

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
        "items": page_items
    }


    filtered = []
    for row in rows:
        sal = row.get("salary")
        has_sal = bool(sal and str(sal).strip() not in ("", "-", "None", "0"))
        if only_with_salary and not has_sal:
            continue
        if min_salary > 0 and _extract_max_number(sal) < min_salary:
            continue
        filtered.append(row)

    total = len(filtered)
    start = (page - 1) * page_size
    end = start + page_size

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
        "items": filtered[start:end]
    }
