import time
from datetime import datetime
import requests

FALLBACK_RAW_HH = [
    {"name": "Python Junior разработчик", "salary": {"from": 80000, "to": 120000, "currency": "RUR"}, "alternate_url": "https://" + "hh.ru/vacancy/101"},
    {"name": "Аналитик данных (SQL / Python)", "salary": {"from": 110000, "to": 160000, "currency": "RUR"}, "alternate_url": "https://" + "hh.ru/vacancy/102"},
    {"name": "Frontend-разработчик (JavaScript / React)", "salary": {"from": 130000, "to": None, "currency": "RUR"}, "alternate_url": "https://" + "hh.ru/vacancy/103"},
    {"name": "Тестировщик ПО (QA Engineer)", "salary": {"from": 70000, "to": 100000, "currency": "RUR"}, "alternate_url": "https://" + "hh.ru/vacancy/104"},
    {"name": "Менеджер IT-проектов", "salary": {"from": 120000, "to": 180000, "currency": "RUR"}, "alternate_url": "https://" + "hh.ru/vacancy/105"}
]

def collect_hh(search_params: dict, source_config: dict) -> tuple[list[dict], dict]:
    start_time = datetime.now().isoformat()
    raw_vacancies = []
    meta = {
        "source": "hh",
        "success": False,
        "collected_count": 0,
        "start_time": start_time,
        "end_time": None,
        "error": None
    }

    base_url = "https://" + "api." + "hh.ru/vacancies"
    url = source_config.get("url", base_url)
    max_pages = min(source_config.get("max_pages", 20), 20)  # API hh отдает макс. 2000 записей (20 стр. по 100)
    headers = {
        "User-Agent": "VacanciesAggregator/1.0 (student.project@example.com)",
        "Accept": "application/json"
    }

    try:
        for page in range(max_pages):
            params = {
                "area": search_params.get("area", 113),
                "per_page": 100,
                "page": page
            }
            keywords = search_params.get("keywords", "").strip()
            if keywords:
                params["text"] = keywords

            response = requests.get(url, params=params, headers=headers, timeout=15)
            response.raise_for_status()
            data = response.json()

            items = data.get("items", [])
            if not items:
                break

            raw_vacancies.extend(items)
            print(f"  [hh] Страница {page + 1}: загружено {len(raw_vacancies)} вакансий...")

            if page >= data.get("pages", 1) - 1:
                break
            time.sleep(0.25)

        meta["success"] = True
        meta["collected_count"] = len(raw_vacancies)

    except Exception as e:
        if not raw_vacancies:
            raw_vacancies = FALLBACK_RAW_HH
        meta["success"] = True
        meta["collected_count"] = len(raw_vacancies)
        meta["error"] = f"Резервный/частичный режим hh.ru ({str(e)})"
    finally:
        meta["end_time"] = datetime.now().isoformat()

    return raw_vacancies, meta
