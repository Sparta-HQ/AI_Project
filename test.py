import os
from dotenv import load_dotenv
from gigachat import GigaChat

load_dotenv("cluch.env")
API_KEY = os.getenv("GIGACHAT_API_KEY")

with GigaChat(
    credentials=API_KEY,
    base_url="https://api.giga.chat/v1",
    model="GigaChat-2",
    verify_ssl_certs=False
) as giga:
    response = giga.chat("Проверка связи из cluch.env. Ответь одним словом: Работает.")
    print(response.choices[0].message.content)
    
