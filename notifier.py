
import os
import time
import httpx
from dotenv import load_dotenv

load_dotenv("cluch.env")

def upload_image_to_max(token: str, image_bytes: bytes, filename: str, content_type: str) -> dict | None:
    upload_init_url = "https://" + "platform-api2.max.ru/uploads?type=image"

    headers = {"Authorization": token}

    res = httpx.post(upload_init_url, headers=headers, verify=False, timeout=15.0)
    if res.status_code != 200:
        return None

    upload_url = res.json().get("url")
    if not upload_url:
        return None

    files = {"data": (filename or "screenshot.png", image_bytes, content_type or "image/png")}
    upload_res = httpx.post(upload_url, headers=headers, files=files, verify=False, timeout=30.0)
    if upload_res.status_code != 200:
        return None

    time.sleep(1.5)
    return upload_res.json()

def send_max_notification(
    lead_data: dict,
    image_bytes: bytes | None = None,
    filename: str | None = None,
    content_type: str | None = None,
    source_label: str = "Веб-панель"
) -> tuple[bool, str]:
    token = os.getenv("MAX_BOT_TOKEN")
    user_id = os.getenv("MAX_USER_ID")

    if not token or not user_id:
        return False, "Не указаны MAX_BOT_TOKEN или MAX_USER_ID в файле cluch.env"

    urgency = lead_data.get("urgency", "—")
    urgent_mark = "🔥 СРОЧНАЯ ЗАЯВКА!" if str(urgency).lower() == "высокая" else "📩 Новая заявка"

    text = (
        f"{urgent_mark} ({source_label})\n\n"
        f"👤 Клиент: {lead_data.get('client_name') or 'Не указано'}\n"
        f"📞 Телефон: {lead_data.get('phone') or 'Не указан'}\n"
        f"📧 Email / Контакт: {lead_data.get('email') or 'Не указан'}\n"
        f"🛠 Тема / Услуга: {lead_data.get('service_type') or '—'}\n"
        f"💰 Бюджет / Счёт: {lead_data.get('budget') or 'Не указан'}\n"
        f"⚡ Срочность: {urgency}\n\n"
        f"📝 Суть: {lead_data.get('summary') or '—'}"
    )

    payload: dict = {"text": text}

    if image_bytes:
        uploaded_payload = upload_image_to_max(token, image_bytes, filename or "screen.png", content_type or "image/png")
        if uploaded_payload:
            payload["attachments"] = [{"type": "image", "payload": uploaded_payload}]

    url = "https://" + f"platform-api2.max.ru/messages?user_id={user_id}"
    headers = {
        "Authorization": token,
        "Content-Type": "application/json",
    }

    try:
        response = httpx.post(url, headers=headers, json=payload, verify=False, timeout=15.0)
        if response.status_code == 200:
            return True, "Уведомление успешно отправлено в MAX!"
        return False, f"Ошибка API MAX ({response.status_code}): {response.text}"
    except Exception as e:
        return False, f"Ошибка соединения с MAX: {e}"
