import time
import schedule
from pipeline import run_pipeline

def job():
    print("[Планировщик] Запуск планового обновления витрины вакансий...")
    run_pipeline(keywords="", pages_per_region=2)

if __name__ == "__main__":
    print("Планировщик запущен. Первый сбор прямо сейчас, далее — каждые 30 минут.")
    job()
    schedule.every(30).minutes.do(job)

    while True:
        schedule.run_pending()
        time.sleep(1)
