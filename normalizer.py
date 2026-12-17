import requests

def normalize(vacancies, mapping):
    result = []
    report = []
    if not vacancies:
        report.append("Список пуст!")
        return result, report
    for v in vacancies:
        source = v.get("source")
        if source not in mapping:
            report.append("Неизвестный источник: " + str(source))
            continue
        new_vacancy = {}
        incomplete = False
        for field, key in mapping[source].items():
            value = v.get(key)
            if source == "hh" and field == "зарплата":
                if value:
                    salary_from = value.get("from")
                    salary_to = value.get("to")
                    value = str(salary_from or "") + "-" + str(salary_to or "")
            if value is None or value == "":
                incomplete = True
            new_vacancy[field] = value
        if incomplete:
            report.append("Неполные данные: вакансия №" + str(len(result) + 1))
        result.append(new_vacancy)
    return result, report
if __name__ == "__main__":
    vac = []
    url = "https://opendata.trudvsem.ru/api/v1/vacancies"
    response = requests.get(url)
    response.raise_for_status()
    data = response.json()
    for item in data["results"]["vacancies"]:
        v = item["vacancy"]
        v["source"] = "trudvsem"
        vac.append(v)
    url1 = "https://api.hh.ru/vacancies"
    response1 = requests.get(
        url1,
        params={"area": 113, "per_page": 100, "page": 0},
        headers={"User-Agent": "VacanciesParser/1.0"}
    )
    response1.raise_for_status()
    data1 = response1.json()

    for v in data1.get("items", []):
        v["source"] = "hh"
        vac.append(v)
    mapping = {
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

    result, report = normalize(vac, mapping)
    print("ВАКАНСИИ:")
    print(result)
    print("ОТЧЁТ:")
    print(report)
    print("Всего вакансий:", len(result))
    print("Количество ошибок:", len(report))