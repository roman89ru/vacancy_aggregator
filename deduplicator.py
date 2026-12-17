def remove_duplicates(vacancies: list[dict]) -> list[dict]:
    """Удаляет дубликаты из списка нормализованных вакансий."""
    unique_vacancies = []
    seen_links = set()

    for vac in vacancies:
        link = vac.get("ссылка")
        if link and link in seen_links:
            continue
        if link:
            seen_links.add(link)
        unique_vacancies.append(vac)

    return unique_vacancies
