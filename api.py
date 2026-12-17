from fastapi import FastAPI, BackgroundTasks
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from database import get_vacancies, init_db
from pipeline import run_pipeline

app = FastAPI(title="Агрегатор вакансий")

init_db()
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def read_index():
    return FileResponse("static/index.html")

@app.get("/api/vacancies")
def api_get_vacancies(q: str = "", source: str = "all", min_salary: int = 0, only_salary: bool = False, sort: str = "newest", page: int = 1):
    return get_vacancies(
        keyword=q,
        source=source,
        min_salary=min_salary,
        only_with_salary=only_salary,
        sort_by=sort,
        page=page,
        page_size=50
    )

@app.post("/api/collect")
def api_trigger_collect(background_tasks: BackgroundTasks, q: str = ""):
    background_tasks.add_task(run_pipeline, keywords=q, max_pages=15)
    return {"status": "started", "message": "Массовый сбор вакансий запущен в фоне"}
