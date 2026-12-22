import json
import os
from dotenv import load_dotenv
from gigachat import GigaChat
from gigachat.models import Chat, Messages, MessagesRole

load_dotenv("cluch.env")
API_KEY = os.getenv("GIGACHAT_API_KEY")

SYSTEM_PROMPT = """
Ты — профессиональный аналитик входящих заявок для бизнеса.
Твоя задача: извлечь данные из неструктурированного текста клиента и вернуть ТОЛЬКО валидный JSON без пояснений, приветствий и markdown-разметки (без ```json).

Используй строго следующую структуру ключей:
{
  "client_name": "Имя клиента или null, если не указано",
  "phone": "Телефон в формате +7... или null, если не указан",
  "email": "Email или null, если не указан",
  "service_type": "Суть запроса / категория услуги (кратко, 2-5 слов)",
  "budget": "Указанный бюджет числом или строкой, либо null",
  "urgency": "Высокая / Средняя / Низкая (определи по контексту и срокам)",
  "summary": "Краткая выжимка задачи в 1 предложение для менеджера"
}
"""

def parse_lead(raw_text: str) -> dict:
    with GigaChat(
        credentials=API_KEY,
        base_url="https://api.giga.chat/v1",
        model="GigaChat-2",
        verify_ssl_certs=False
    ) as giga:
        payload = Chat(
            messages=[
                Messages(role=MessagesRole.SYSTEM, content=SYSTEM_PROMPT),
                Messages(role=MessagesRole.USER, content=raw_text),
            ],
            temperature=0.1,
        )
        response = giga.chat(payload)
        content = response.choices[0].message.content.strip()

        if content.startswith("```"):
            content = content.strip("`").removeprefix("json").strip()

        return json.loads(content)

if __name__ == "__main__":
    sample_lead = """
    Добрый день!! Меня зовут Алексей, пишу по поводу настройки рекламы и чат-бота для нашего автосервиса.
    Нужно запустить желательно уже в эту пятницу, горим по срокам! По бюджету рассчитываем где-то на 45-50 тысяч.
    Перезвоните мне пожалуйста на 8 916 555-44-33 или напишите на alex.auto@mail.ru.
    """
    result = parse_lead(sample_lead)
    print(json.dumps(result, ensure_ascii=False, indent=2))

