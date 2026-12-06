import os
from celery import Celery

# Указываем настройки Django по умолчанию для программы celery
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('config')

# Загружаем конфигурацию из settings.py с префиксом CELERY_
app.config_from_object('django.conf:settings', namespace='CELERY')

# Автоматически находим задачи (файлы tasks.py) во всех зарегистрированных приложениях
app.autodiscover_tasks()
