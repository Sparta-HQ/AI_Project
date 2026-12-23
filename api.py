import io
import json
import os
import pandas as pd
from fastapi import FastAPI, Form, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from gigachat import GigaChat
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


@app.post("/parse-price")
async def parse_price(
    recipient_email: str = Form(""),
    file: UploadFile = File(...),
):
    try:
        raw_bytes = await file.read()
        fname = (file.filename or "price.csv").lower()

        if fname.endswith(".csv"):
            try:
                df = pd.read_csv(io.BytesIO(raw_bytes), sep=None, engine="python")
            except Exception:
                df = pd.read_csv(io.BytesIO(raw_bytes), sep=";", encoding="cp1251")
        else:
            df = pd.read_excel(io.BytesIO(raw_bytes))

        # Берём первые 40 строк, чтобы уложиться в быстрый ответ
        df_sample = df.fillna("").head(40)
        table_text = df_sample.to_csv(index=False)

        prompt = (
            "Ты AI-аналитик отдела маркетплейсов. Разбери сырой прайс поставщика и приведи товары к единому стандарту.\n"
            "Верни СТРОГО валидный JSON-массив объектов (без markdown и пояснений), где у каждого товара поля:\n"
            '{"sku": "артикул или код", "name": "чистое название товара", "category": "категория", '
            '"price": "цена числом или 0", "stock": "остаток числом или 0", "issue": "проблема (например: Нет в наличии / Цена не указана / ОК)"}\n\n'
            f"Исходная таблица:\n{table_text[:9000]}"
        )

        api_key = os.getenv("GIGACHAT_API_KEY", "").strip()
        items = []

        if api_key:
            with GigaChat(credentials=api_key, model="GigaChat-2", verify_ssl_certs=False) as giga:
                resp = giga.chat(prompt)
                content = resp.choices[0].message.content.strip()
                if "```" in content:
                    content = content.split("```")[1]
                    if content.startswith("json"):
                        content = content[4:]
                items = json.loads(content.strip())

        # Уведомляем тебя в MAX, что кто-то протестировал AI-обработчик прайсов
        try:
            send_max_notification(
                lead_data={
                    "client_name": "Тест AI-обработчика прайсов",
                    "phone": None,
                    "email": recipient_email or "Почта не указана",
                    "service_type": f"Разбор файла: {file.filename} ({len(items)} поз.)",
                    "budget": "Демо для работодателя",
                    "urgency": "Высокая",
                    "summary": f"Пользователь загрузил прайс {file.filename}, GigaChat разобрал {len(items)} позиций.",
                },
                source_label="Демо-лендинг Маркетплейсы",
            )
        except Exception:
            pass

        return {
            "success": True,
            "filename": file.filename,
            "total_rows": len(df),
            "items": items,
        }
    except Exception as e:
        return {"success": False, "message": f"Ошибка обработки файла: {str(e)}"}
