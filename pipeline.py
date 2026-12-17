import time
from collectors.hh_collector import collect_hh
from collectors.trudvsem_collector import stream_trudvsem
from normalizer import normalize
from deduplicator import remove_duplicates
from database import save_vacancies_bulk

MAPPING = {
    "trudvsem": {
        "название": "job-name",
        "зарплата": "salary_min",
        "ссылка": "vac_url"
    },
    "hh": {
        "название": "name",
        "зарплата": "salary",
        "ссылка": "alternate_url"
    }
}

def _process_and_save_batch(raw_items: list[dict], source_name: str) -> int:
    """Прогоняет одну порцию через твой нормализатор, дедупликатор и сразу пишет в БД."""
    prepared = []
    for item in raw_items:
        vac_copy = dict(item)
        vac_copy["source"] = source_name
        prepared.append(vac_copy)

    # Вызов ТВОЕГО нормализатора (без изменений)
    normalized, _ = normalize(prepared, MAPPING)
    unique = remove_duplicates(normalized)

    records = [(vac, source_name) for vac in unique]
    return save_vacancies_bulk(records)

def run_pipeline(keywords: str = "", area: int = 113, pages_per_region: int = 2):
    t0 = time.time()
    print(f"=== Запуск потокового сбора (запрос: '{keywords or 'Все вакансии'}') ===")
    total_saved = 0

    # 1. Быстрая порция с HeadHunter сразу попадает на сайт
    hh_raw, hh_meta = collect_hh({"keywords": keywords, "area": area}, {"max_pages": 3})
    if hh_raw:
        saved = _process_and_save_batch(hh_raw, "hh")
        total_saved += saved
        print(f"[Порция hh] Сразу добавлено на сайт: +{saved} вакансий ({round(time.time() - t0, 1)} сек)")

    # 2. Потоковая загрузка с «Работа России» порциями по ~200 штук
    batch_num = 0
    for raw_batch in stream_trudvsem({"keywords": keywords}, {"pages_per_region": pages_per_region}):
        batch_num += 1
        saved = _process_and_save_batch(raw_batch, "trudvsem")
        total_saved += saved
        print(f"[Порция trudvsem #{batch_num}] Сразу добавлено на сайт: +{saved} (всего новых: {total_saved}, прошло {round(time.time() - t0, 1)} сек)")

    print(f"=== Сбор завершён за {round(time.time() - t0, 1)} сек. Итого новых вакансий: +{total_saved} ===\n")

if __name__ == "__main__":
    run_pipeline(pages_per_region=2)
