from fastapi import FastAPI, Form, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from parser import parse_lead
from notifier import send_max_notification

app = FastAPI(title="SPARTA AI Lead Receiver")

# Разрешаем вашему сайту отправлять сюда запросы из браузера
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def health_check():
    return {"status": "ok", "service": "SPARTA AI Lead Receiver"}

@app.post("/submit-lead")
async def submit_lead(
    client_name: str = Form(""),
    contact: str = Form(""),
    topic: str = Form("Заявка с сайта"),
    message: str = Form(...),
    screenshot: UploadFile | None = File(None),
):
    raw_text = (
        f"Источник: Сайт SPARTA Algo & Risk HQ\n"
        f"Категория: {topic}\n"
        f"Имя: {client_name}\n"
        f"Контакт: {contact}\n"
        f"Сообщение: {message}"
    )

    # 1. Пробуем разобрать заявку через GigaChat
    try:
        lead_data = parse_lead(raw_text)
        if not lead_data.get("client_name") and client_name:
            lead_data["client_name"] = client_name
        if not lead_data.get("email") and contact:
            lead_data["email"] = contact
        if not lead_data.get("service_type"):
            lead_data["service_type"] = topic
    except Exception:
        # Страховка: если нейросеть ответила с задержкой, заявка всё равно дойдёт
        lead_data = {
            "client_name": client_name or "Не указано",
            "phone": None,
            "email": contact or "Не указан",
            "service_type": topic,
            "budget": "Не указан",
            "urgency": "Средняя",
            "summary": message[:300],
        }

    # 2. Читаем скриншот, если пользователь его прикрепил
    image_bytes = None
    filename = None
    content_type = None
    if screenshot and screenshot.filename:
        image_bytes = await screenshot.read()
        filename = screenshot.filename
        content_type = screenshot.content_type

    # 3. Отправляем карточку со скриншотом в мессенджер MAX
    ok, status_msg = send_max_notification(
        lead_data=lead_data,
        image_bytes=image_bytes,
        filename=filename,
        content_type=content_type,
        source_label="Сайт SPARTA-HQ",
    )

    if ok:
        return {"success": True, "message": "Заявка обработана ИИ и отправлена разработчику!"}
    return {"success": False, "message": status_msg}
