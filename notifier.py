import os
import httpx
from dotenv import load_dotenv

load_dotenv("cluch.env")

def send_max_notification(lead_data: dict) -> tuple[bool, str]:
    token = os.getenv("MAX_BOT_TOKEN")
    user_id = os.getenv("MAX_USER_ID")

    if not token or not user_id:
        return False, "Не указаны MAX_BOT_TOKEN или MAX_USER_ID в файле cluch.env"

    urgency = lead_data.get("urgency", "—")
    urgent_mark = "🔥 СРОЧНАЯ ЗАЯВКА!" if str(urgency).lower() == "высокая" else "📩 Новая заявка"

    text = (
        f"{urgent_mark}\n\n"
        f"👤 Клиент: {lead_data.get('client_name') or 'Не указано'}\n"
        f"📞 Телефон: {lead_data.get('phone') or 'Не указан'}\n"
        f"📧 Email: {lead_data.get('email') or 'Не указан'}\n"
        f"🛠 Услуга: {lead_data.get('service_type') or '—'}\n"
        f"💰 Бюджет: {lead_data.get('budget') or 'Не указан'}\n"
        f"⚡ Срочность: {urgency}\n\n"
        f"📝 Суть: {lead_data.get('summary') or '—'}"
    )

    url = "https://" + f"platform-api2.max.ru/messages?user_id={user_id}"
    headers = {
        "Authorization": token,
        "Content-Type": "application/json",
    }

    try:
        response = httpx.post(url, headers=headers, json={"text": text}, verify=False, timeout=10.0)
        if response.status_code == 200:
            return True, "Уведомление успешно отправлено в MAX!"
        return False, f"Ошибка API MAX ({response.status_code}): {response.text}"
    except Exception as e:
        return False, f"Ошибка соединения с MAX: {e}"
