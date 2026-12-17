from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import time
import requests

ALL_REGION_CODES = [
    f"{i:02d}00000000000" for i in range(1, 96)
    if i not in (80, 81, 82, 84, 85, 88)
] + ["9900000000000"]

API_BASE = "".join(["https://", "opendata.", "trudvsem.ru", "/api/v1/vacancies"])

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) VacanciesAggregator/1.0",
    "Accept": "application/json"
})

def _fetch_region_page(args: tuple[str, int, str]) -> list[dict]:
    region_code, offset, keywords = args
    url = f"{API_BASE}/region/{region_code}"
    params = {"limit": 100, "offset": offset}
    if keywords:
        params["text"] = keywords

    try:
        time.sleep(0.1)
        response = session.get(url, params=params, timeout=15)
        if not response.ok:
            return []
        data = response.json()
        items = data.get("results", {}).get("vacancies", [])
        return [item["vacancy"] for item in items if "vacancy" in item]
    except Exception:
        return []

def stream_trudvsem(search_params: dict, source_config: dict):
    """Потоково отдаёт пачки вакансий по мере их загрузки (генератор)."""
    keywords = search_params.get("keywords", "").strip()
    pages_per_region = source_config.get("pages_per_region", 2)

    # Быстрая проверка связи
    try:
        test_resp = session.get(f"{API_BASE}/region/7700000000000", params={"limit": 5}, timeout=10)
        if not test_resp.ok:
            print(f"  [trudvsem ОШИБКА]: API вернуло код {test_resp.status_code}")
            return
    except Exception as e:
        print(f"  [trudvsem ОШИБКА]: Сервер недоступен ({e})")
        return

    tasks = []
    # Сначала ставим крупные регионы (Москва, СПб, МО, Екатеринбург, Казань, Новосибирск), чтобы первыми пришли самые интересные вакансии
    priority_regions = ["7700000000000", "7800000000000", "5000000000000", "6600000000000", "1600000000000", "5400000000000"]
    ordered_regions = priority_regions + [r for r in ALL_REGION_CODES if r not in priority_regions]

    for reg in ordered_regions:
        for page in range(pages_per_region):
            tasks.append((reg, page * 100, keywords))

    buffer = []
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(_fetch_region_page, task) for task in tasks]
        for future in as_completed(futures):
            batch = future.result()
            if batch:
                buffer.extend(batch)
                # Как только накопилось 200 вакансий — сразу отдаём их дальше в конвейер
                if len(buffer) >= 200:
                    yield buffer
                    buffer = []

    if buffer:
        yield buffer
