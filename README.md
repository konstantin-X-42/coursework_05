# Платформа онлайн-обучения (DRF API) <img width="137" height="41" alt="Skypro" src="https://github.com/user-attachments/assets/ac708293-d4d3-4222-980d-a89643052ae0" />

REST API для платформы онлайн-обучения на базе **Django** и **Django REST Framework**. Реализованы кастомная модель пользователя с авторизацией по `email`, CRUD для курсов, уроков и пользователей, валидация ссылок на внешние видеоресурсы, подписка на обновления курсов, пагинация, история платежей с фильтрацией, интеграция с платёжной системой **Stripe** (создание сессии оплаты и проверка её статуса), интерактивная документация API (**Swagger / ReDoc**), аутентификация по **JWT-токенам**, разграничение прав доступа, асинхронные и периодические фоновые задачи на базе **Celery**, **Redis** и **django-celery-beat**, а также полное тестовое покрытие всех эндпоинтов с проверкой через `coverage`.

---

## Основной функционал

* **Аутентификация и регистрация (JWT):**
  * Регистрация новых пользователей (`POST /register/`) с проверкой уникальности `email` и безопасным хешированием пароля (`set_password`).
  * Получение пары токенов `access` и `refresh` (`POST /login/`) и обновление токена (`POST /token/refresh/`) на базе `djangorestframework-simplejwt`.
  * Все эндпоинты API закрыты для неавторизованных пользователей по умолчанию (`IsAuthenticated`), кроме `/register/`, `/login/`, `/token/refresh/`, `/swagger/` и `/redoc/`.
* **Асинхронные и периодические фоновые задачи (Celery + Redis + Celery Beat):**
  * **Асинхронная рассылка уведомлений (`materials/tasks.py`):** при обновлении курса или входящих в него уроков фоновая задача `send_course_update_email` отправляет email-уведомления всем пользователям, подписанным на данный курс (`Subscription`).
  * **Защита от спама (интервал 4 часа):** в модели `Course` отслеживается дата и время последнего обновления (`updated_at`), и рассылка запускается только в том случае, если с момента предыдущего обновления курса прошло более 4 часов.
  * **Периодическая блокировка неактивных пользователей (`users/tasks.py` + `celery-beat`):** настроена ежедневная периодическая задача `deactivate_inactive_users` в `CELERY_BEAT_SCHEDULE`, которая проверяет поле `last_login` активных пользователей и блокирует (`is_active=False`) тех, кто не заходил на платформу более 30 дней.
* **Интерактивная документация API (Swagger / ReDoc):**
  * Подключена библиотека `drf-yasg` для автоматической генерации спецификации OpenAPI и интерактивной документации по адресам `/swagger/`, `/redoc/` и `/swagger.json`.
  * Настроена схема авторизации `Bearer Token` (`SWAGGER_SETTINGS`) для тестирования защищённых эндпоинтов прямо из интерфейса Swagger UI.
  * Для нестандартных эндпоинтов (`POST /courses/subscribe/` и `GET /payments/status/<session_id>/`) добавлено ручное описание параметров запроса, примеров ответов и кодов ошибок через декоратор `@swagger_auto_schema`.
* **Разграничение прав доступа и роли:**
  * **Владелец (`owner`):** при создании курса или урока текущий пользователь автоматически назначается его владельцем (`perform_create`). Обычный пользователь видит в списке и может просматривать, редактировать и удалять только свои курсы и уроки (`IsOwner`).
  * **Модератор (группа `moders`):** видит и может просматривать и редактировать любые курсы и уроки (`IsModer`), но не может создавать новые или удалять существующие объекты.
  * **Защита профилей пользователей:** любой авторизованный пользователь может просматривать список и профили других пользователей, но при просмотре чужого профиля скрываются `last_name`, `payments` и пароль (`UserPublicSerializer`). Редактирование (`PUT`/`PATCH`) и удаление (`DELETE`) профиля разрешено только его владельцу (`IsCurrentUser`).
* **Учебные материалы, валидация, подписки и пагинация:**
  * Полный CRUD для курсов (`ModelViewSet`) и уроков (`GenericAPIView`) с выводом количества уроков (`lessons_count`), статуса подписки текущего пользователя (`is_subscribed`) и вложенного списка уроков в курсе.
  * **Валидация видеоссылок (`YoutubeValidator`):** при создании и редактировании уроков допускаются ссылки только на ресурс `youtube.com` (`400 Bad Request` при указании стороннего источника).
  * **Подписка на обновления курса (`Subscription`):** эндпоинт `POST /courses/subscribe/` позволяет пользователю оформить или отменить подписку на выбранный курс (`"подписка добавлена"` / `"подписка удалена"`).
  * **Постраничная пагинация (`MaterialsPagination`):** реализован пагинатор для списков курсов и уроков (`page_size = 5`, поддержка параметра запроса `?page_size=`, ограничение `max_page_size = 50`).
* **Платежи, фильтрация и интеграция со Stripe:**
  * История платежей (`GET /payments/`) с фильтрацией по курсу (`paid_course`), уроку (`paid_lesson`), способу оплаты (`payment_method`) и сортировкой по дате (`payment_date`).
  * **Оплата через Stripe (`POST /payments/create/`):** взаимодействие с платёжным шлюзом вынесено в сервисные функции (`users/services.py`: создание продукта, цены в копейках и платёжной сессии Stripe Checkout). При создании платежа в модели `Payment` автоматически сохраняются идентификатор сессии (`session_id`) и ссылка на оплату (`payment_link`).
  * **Проверка статуса платежа (`GET /payments/status/<session_id>/`):** получение актуального статуса платёжной сессии (`status`, `payment_status`, `amount_total`, `currency`) из Stripe по идентификатору сессии.
* **Полное тестирование и покрытие кода:**
  * Написаны юнит- и интеграционные API-тесты (`APITestCase`) для **всех эндпоинтов проекта** (`materials` и `users`): CRUD курсов и уроков, валидатор ссылок, подписки, регистрация, JWT-токены, управление профилем и фильтрация платежей, с замером покрытия через `coverage` (покрытие бизнес-логики 91–100%).

---

## Технологический стек

* Python 3.12+
* Django 5.2 / Django REST Framework
* Celery / Redis / django-celery-beat / eventlet
* djangorestframework-simplejwt
* drf-yasg (Swagger / ReDoc)
* stripe (интеграция платёжной системы)
* django-filter
* Pillow
* coverage
* PostgreSQL / SQLite
* Poetry

---

## Установка и запуск проекта

1. **Клонируйте репозиторий и перейдите в директорию проекта:**
   ```bash
   git clone <URL_вашего_репозитория>
   cd 33_Django_DZ
   ```

2. **Установите зависимости через Poetry:**
   ```bash
   poetry install
   ```

3. **Настройте переменные окружения:**
   Создайте файл `.env` в корне проекта на основе `.env.sample` и заполните:
   * общие настройки Django (`SECRET_KEY`, `DEBUG`);
   * параметры подключения к БД;
   * секретный тестовый ключ Stripe (`STRIPE_API_KEY=sk_test_...`);
   * параметры подключения к Redis (`CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`);
   * настройки почтового SMTP-сервера (`EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_SSL`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` — если логин и пароль не заданы, письма автоматически выводятся в консоль воркера Celery).

4. **Примените миграции базы данных (включая таблицы `django_celery_beat`):**
   ```bash
   poetry run python manage.py migrate
   ```

5. **Загрузите фикстуру группы модераторов (`moders`) и тестовые платежи:**
   ```bash
   poetry run python manage.py loaddata users/fixtures/groups.json
   poetry run python manage.py loaddata payments_fixture.json
   ```

6. **Запустите сервер Redis (в отдельном терминале или через Docker):**
   ```bash
   # В Windows (через установленный redis-server):
   Start-Process "C:\Users\User\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\redis-server.lnk"

   # Или через Docker:
   docker run -d -p 6379:6379 redis
   ```

7. **Запустите обработчик фоновых задач Celery Worker (в новой вкладке терминала):**
   ```bash
   # Для Windows (с пулом eventlet):
   poetry run celery -A config worker -l INFO -P eventlet

   # Для Linux / macOS:
   poetry run celery -A config worker -l INFO
   ```

8. **Запустите планировщик периодических задач Celery Beat (в новой вкладке терминала):**
   ```bash
   poetry run celery -A config beat -l INFO
   ```

9. **Создайте суперпользователя (при необходимости) и запустите веб-сервер Django:**
   ```bash
   poetry run python manage.py createsuperuser
   poetry run python manage.py runserver
   ```

* Главная страница API: http://127.0.0.1:8000
* Административная панель Django: http://127.0.0.1:8000/admin/
* Документация Swagger UI: http://127.0.0.1:8000/swagger/
* Документация ReDoc: http://127.0.0.1:8000/redoc/

---

## Тестирование и проверка покрытия (Coverage)

1. **Запуск всех автотестов с замером покрытия:**
   ```bash
   poetry run coverage run --source='.' manage.py test
   ```

2. **Вывод отчета о покрытии в консоль:**
   ```bash
   poetry run coverage report
   ```

3. **Генерация и сохранение HTML-отчета о покрытии (`htmlcov/index.html`):**
   ```bash
   poetry run coverage html
   ```

---

## Основные эндпоинты API

### Документация API
* `GET /swagger/` — интерактивная документация Swagger UI
* `GET /redoc/` — документация в формате ReDoc
* `GET /swagger.json` / `GET /swagger.yaml` — схема спецификации OpenAPI

### Авторизация и пользователи
* `POST /register/` — регистрация нового пользователя (`AllowAny`)
* `POST /login/` — получение JWT-токенов `access` и `refresh` (`AllowAny`)
* `POST /token/refresh/` — обновление `access`-токена (`AllowAny`)
* `GET /users/` — список пользователей (публичные данные без фамилии и платежей)
* `GET /users/<id>/` — просмотр профиля (полные данные для владельца, сокращенные для остальных)
* `PUT / PATCH /users/<id>/` — редактирование профиля (только владелец профиля)
* `DELETE /users/delete/<id>/` — удаление профиля (только владелец профиля)

### Курсы, уроки, подписки и платежи
---

## Структура проекта

```text
coursework_05/                      # Корневая директория курсового проекта «Трекер полезных привычек» (DRF)
│
├── config/                         # Главная конфигурационная папка проекта Django
│   ├── __init__.py                 # Инициализация пакета конфигурации проекта
│   ├── asgi.py                     # Асинхронный интерфейс веб-сервера
│   ├── settings.py                 # Настройки проекта: PostgreSQL из .env, DRF, JWT-авторизация, CORS и кастомный AUTH_USER_MODEL
│   ├── urls.py                     # Главный файл маршрутизации проекта (подключены админка, users/ и habits/)
│   └── wsgi.py                     # Синхронный интерфейс веб-сервера
│
├── habits/                         # Приложение «Привычки» (CRUD привычек, публичные привычки и валидация по ТЗ)
│   ├── migrations/                 # Папка миграций приложения в базе данных
│   │   ├── 0001_initial.py         # Начальная миграция создания модели Habit
│   │   └── __init__.py             # Инициализация пакета миграций приложения habits
│   ├── __init__.py                 # Инициализация пакета приложения habits
│   ├── admin.py                    # Регистрация модели Habit в административной панели Django с фильтрацией и поиском
│   ├── apps.py                     # Конфигурация приложения habits
│   ├── models.py                   # Модель БД Habit (место, время, действие, признак приятной/публичной привычки, периодичность, награда, длительность)
│   ├── paginators.py               # Класс постраничной пагинации HabitPagination (вывод по 5 привычек на страницу)
│   ├── permissions.py              # Кастомный класс прав доступа IsOwner (разрешает просмотр/изменение/удаление только владельцу)
│   ├── serializers.py              # Сериализатор HabitSerializer с подключением комплексной валидации
│   ├── tests.py                    # Модуль для будущих автотестов приложения habits
│   ├── urls.py                     # Маршруты API привычек (список своих, публичных, создание, просмотр, обновление, удаление)
│   ├── validators.py               # Валидатор validate_habit (проверка 120 сек, периодичности 1–7 дней, связей и вознаграждений)
│   └── views.py                    # Generic-контроллеры CRUD для личных привычек и просмотра списка публичных привычек
│
├── users/                          # Приложение «Пользователи» (Кастомная модель, регистрация и JWT-авторизация)
│   ├── migrations/                 # Папка миграций пользователей в базе данных
│   │   ├── 0001_initial.py         # Начальная миграция создания кастомной модели User
│   │   └── __init__.py             # Инициализация пакета миграций приложения users
│   ├── __init__.py                 # Инициализация пакета приложения users
│   ├── admin.py                    # Регистрация кастомной модели User в админ-панели с поддержкой входа по email и поля tg_chat_id
│   ├── apps.py                     # Конфигурация приложения users
│   ├── models.py                   # Кастомная модель User (авторизация по email, поле tg_chat_id) и менеджер UserManager
│   ├── serializers.py              # Сериализатор UserRegisterSerializer для регистрации и хеширования пароля
│   ├── tests.py                    # Модуль для будущих автотестов приложения users
│   ├── urls.py                     # Маршруты регистрации (register/) и получения/обновления JWT-токенов (login/, token/refresh/)
│   └── views.py                    # Контроллер UserCreateAPIView для регистрации новых пользователей
│
├── .env                            # Файл с секретными переменными окружения (ключи Django, параметры доступа к PostgreSQL)
├── .env.sample                     # Шаблон файла с переменными окружения для репозитория
├── .gitignore                      # Список служебных файлов и папок, игнорируемых системой Git
├── manage.py                       # Главный управляющий скрипт Django-проекта
├── pyproject.toml                  # Конфигурационный файл Poetry со списком зависимостей (Django, DRF, SimpleJWT, CORS, drf-yasg)
├── poetry.lock                     # Зафиксированные версии установленных библиотек Poetry
└── README.md                       # Документация проекта

```
### Основные команды
#### 30.1 инициализируем новый проект Poetry в текущей директории (если pyproject.toml еще не создан)
poetry init -n

#### 30.1 устанавливаем Django, Django REST Framework и библиотеку Pillow через Poetry
poetry add django djangorestframework pillow

#### 30.1 создаем новый Django-проект с именем config внутри виртуального окружения Poetry
poetry run django-admin startproject config .

#### 30.1 создаем приложение users для модели кастомного пользователя
poetry run python manage.py startapp users

#### 30.1 создаем приложение materials для моделей курса и урока
poetry run python manage.py startapp materials

#### 30.1 запускаем тестовый сервер Django через Poetry для проверки работоспособности проекта
poetry run python manage.py runserver

#### 30.1 генерируем файлы миграций для созданных моделей в приложениях users и materials
poetry run python manage.py makemigrations

#### 30.1 применяем все миграции и создаем таблицы в базе данных
poetry run python manage.py migrate

#### 30.2 запускаем кастомную команду для наполнения таблицы платежей тестовыми данными
poetry run python manage.py fill_payments

#### 30.2 выгружаем данные платежей напрямую в файл payments_fixture.json
poetry run python -Xutf8 manage.py dumpdata users.Payment --indent 2 -o payments_fixture.json

#### 30.2 устанавливаем библиотеку django-filter через Poetry для фильтрации и сортировки в DRF
poetry add django-filter

#### 31 устанавливаем библиотеку djangorestframework-simplejwt для работы с JWT-токенами
poetry add djangorestframework-simplejwt

#### 31 создаем директорию fixtures внутри приложения users
mkdir users\fixtures

#### 31 выгружаем группы пользователей в fixtures
poetry run python -Xutf8 manage.py dumpdata auth.group --indent 2 -o users/fixtures/groups.json

#### 32.1 устанавливаем библиотеку coverage, через Poetry
poetry add --group dev coverage

#### 32.1 Запускаем все тесты с подсчетом покрытия
poetry run coverage run --source='.' manage.py test

#### 32.1 выводим таблицу покрытия в терминал
poetry run coverage report

#### 32.1 Сохраните результат проверки покрытия в HTML-папку htmlcov/ (и/или в файл coverage_report.txt для сдачи ДЗ):bash
poetry run coverage html

#### 32.2 устанавливаем библиотеку drf-yasg для генерации интерактивной документации Swagger и ReDoc
poetry add drf-yasg

#### 32.2 устанавливаем библиотеку stripe для интеграции платежной системы
poetry add stripe

#### 33 устанавливаем Django 5.2 LTS (или снижаемся на версию 5.2, django-celery-beat на django>=6.1 не работает)
poetry add "django>=5.2,<6.0"

#### 33 проверяем установленную версию Django
poetry show django

#### 33 устанавливаем Celery, клиент Redis, планировщик django-celery-beat и eventlet для запуска воркера в Windows
poetry add celery redis django-celery-beat eventlet


#### 33 запускаем обработчик фоновых задач Celery
poetry run celery -A config worker -l INFO -P eventlet

#### 33 запускаем планировщик периодических задач celery-beat (в новой вкладке)
poetry run celery -A config beat -l INFO

#### 33 запускаем локальный сервер Redis через ярлык в Windows (в новой вкладке терминала)
Start-Process "C:\Users\User\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\redis-server.lnk"

#### 33 остановка обработчика Celery планировщика celery-beat
Ctrl + C



http://127.0.0.1:8000/admin/
http://127.0.0.1:8000/users/
http://127.0.0.1:8000/habits/


#### Устанавливаем три библиотеки в Python-проект на базе Django через менеджера зависимостей Poetry
#### - djangorestframework-simplejwt
#### - django-cors-headers
#### - drf-yasg
poetry add djangorestframework-simplejwt django-cors-headers drf-yasg

#### Создаём миграци
python manage.py makemigrations
python manage.py migrate


#### Создаём новое приложение (модуль) habits со стандартной структурой папок и файлов
python manage.py startapp habits

#### Понижаем версию Django в проекте до 5.2 (LTS-версия), чтобы django-celery-beat установился
poetry add "django>=5.2,<6.0" celery redis django-celery-beat requests eventlet

#### Устанавливаем библиотеки для асинхронного выполнения фоновых задач по расписанию и отправки внешних HTTP-запросов
#### - celery
#### - redis
#### - django-celery-beat
#### - requests
#### - eventlet
poetry add celery redis django-celery-beat requests eventlet

#### Запускаем локальный сервер Redis через ярлык в Windows (в новой вкладке терминала)
Start-Process "C:\Users\User\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\redis-server.lnk"

#### В двух отдельных вкладках терминала PyCharm (при запущенном Redis-сервере):
#### Вкладка 1 (Celery Worker)
celery -A config worker -l info -P eventlet

#### Вкладка 2 (Celery Beat)
celery -A config beat -l info

#### Запускаем интерактивную консоль Python с загруженным контекстом и настройками Django-проекта
python manage.py shell
#### Ввеcти в консоль по очереди две строчки тест отправки сообщения ботом в акаунт телеграмм
from habits.services import send_telegram_message
send_telegram_message('1016577309', 'Тестовое сообщение от SkeyCreziBot!')

#### Установка инструментов для проверки покрытия тестами и PEP 8
poetry add --group dev coverage flake8


#### Запуск тестов, проверка покрытия
coverage run --source='.' manage.py test
coverage report -m

#### Форматер текста PEP 8
flake8 --max-line-length=119 --exclude=migrations,.venv