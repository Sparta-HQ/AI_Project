import json
import os
import time
import requests
from dotenv import load_dotenv
from notifier import send_max_notification

load_dotenv()

# --- НАСТРОЙКИ ПОИСКА ---
QUERIES = [
    "AI креатор",
    "ИИ креатор",
    "нейросети маркетплейсы",
    "автоматизация ИИ",
    "n8n"
]

SEEN_FILE = "seen_vacancies.json"
CHECK_INTERVAL_SEC = 15 * 60  # Проверка каждые 15 минут

HEADERS = {
    "User-Agent": "SpartaJobRadar/1.0 (Nocsus2007@gmail.com)"
}

def load_seen():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()

def save_seen(seen_ids):
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(list(seen_ids), f, ensure_ascii=False, indent=2)

def format_salary(sal):
    if not sal:
        return "Не указана"
    s_from = f"от {sal['from']}" if sal.get("from") else ""
    s_to = f"до {sal['to']}" if sal.get("to") else ""
    curr = sal.get("currency", "")
    return f"{s_from} {s_to} {curr}".strip()

def check_hh():
    seen = load_seen()
    new_count = 0

    for query in QUERIES:
        params = {
            "text": query,
            "schedule": "remote",        # Только удалёнка
            "period": 1,                 # За последние 24 часа
            "order_by": "publication_time",
            "per_page": 20
        }
        try:
            resp = requests.get("https://hh.ru", params=params, headers=HEADERS, timeout=15)
            if resp.status_code != 200:
                print(f"⚠️ Ошибка API hh.ru ({resp.status_code}) по запросу '{query}'")
                continue

            items = resp.json().get("items", [])
            for item in items:
                vac_id = str(item["id"])
                if vac_id in seen:
                    continue

                seen.add(vac_id)
                new_count += 1

                title = item.get("name", "Без названия")
                employer = item.get("employer", {}).get("name", "Компания не указана")
                url = item.get("alternate_url", "")
                salary_str = format_salary(item.get("salary"))

                # Формируем карточку в привычном формате для твоего notifier.py
                lead_data = {
                    "client_name": f"🏢 {employer}",
                    "phone": None,
                    "email": url,
                    "service_type": f"💼 {title} (запрос: {query})",
                    "budget": salary_str,
                    "urgency": "Высокая",
                    "summary": f"Свежая удалённая вакансия на hh.ru!\nСсылка: {url}"
                }

                ok, msg = send_max_notification(
                    lead_data=lead_data,
                    source_label="Радар вакансий hh.ru"
                )
                status = "✅" if ok else f"❌ ({msg})"
                print(f"[{time.strftime('%H:%M:%S')}] Найдена: {title} | Отправка в MAX: {status}")
                time.sleep(1.5)

        except Exception as e:
            print(f"⚠️ Сбой при запросе '{query}': {e}")

    save_seen(seen)
    print(f"[{time.strftime('%H:%M:%S')}] Проверка завершена. Новых вакансий: {new_count}")

if __name__ == "__main__":
    print("🚀 Личный радар вакансий hh.ru запущен! Уведомления идут в MAX. Проверка каждые 15 минут...")
    while True:
        check_hh()
        time.sleep(CHECK_INTERVAL_SEC)
