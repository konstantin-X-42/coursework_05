import requests
from django.conf import settings


def send_telegram_message(chat_id: str, text: str) -> None:
    """Отправляет текстовое сообщение пользователю через Telegram Bot API."""
    token = settings.TELEGRAM_BOT_TOKEN
    if not token or not chat_id:
        return

    url = f'https://api.telegram.org/bot{token}/sendMessage'
    params = {
        'chat_id': chat_id,
        'text': text,
    }
    requests.get(url, params=params, timeout=10)
