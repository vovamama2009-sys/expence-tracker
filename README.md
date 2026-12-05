# Expense Tracker — Учёт расходов

Современное веб-приложение для учёта личных доходов и расходов.

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker)

## Описание

Приложение помогает вести учёт личных финансов:

- Добавлять доходы и расходы
- Распределять операции по категориям
- Смотреть сводные отчёты за период
- Опционально рассчитывать налог с доходов
- Красивый тёмный интерфейс

## Стек

| Компонент       | Технология              |
|-----------------|-------------------------|
| Backend         | Python 3.11 + FastAPI   |
| База данных     | SQLite (SQLAlchemy)     |
| Frontend        | HTML / CSS / JavaScript |
| Контейнеризация | Docker + Docker Compose |
| Документация API| Swagger UI (`/docs`)    |

## Возможности

| Функция              | Описание                                      |
|----------------------|-----------------------------------------------|
| Транзакции           | CRUD доходов и расходов                       |
| Категории            | Свои категории с цветами для доходов/расходов |
| Отчёты               | Сводка за период + разбивка по категориям     |
| Налоги (опционально) | Включение/выключение + настраиваемая ставка   |
| Веб-интерфейс        | SPA в тёмной теме                             |

## Быстрый старт

### Вариант 1 — Локально (рекомендуется)

```bash
# Клонировать
git clone <your-repo-url>
cd ExpenseTracker

# Создать виртуальное окружение
python -m venv venv
source venv/bin/activate        # Linux/macOS
# venv\Scripts\activate         # Windows

# Установить зависимости
pip install -r requirements.txt

# Запустить
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Откройте в браузере: **http://localhost:8000**

API-документация (Swagger): **http://localhost:8000/docs**

### Вариант 2 — Docker

```bash
docker compose up -d --build
```

Приложение будет доступно на **http://localhost:8000**

Остановка:

```bash
docker compose down
```

## Примеры запросов к API

### Healthcheck

```bash
curl http://localhost:8000/api/health
```

### Создать транзакцию

```bash
curl -X POST http://localhost:8000/api/transactions \
  -H "Content-Type: application/json" \
  -d '{
    "type": "expense",
    "amount": 1500.00,
    "category_id": 3,
    "date": "2026-12-05",
    "comment": "Обед"
  }'
```

### Список транзакций

```bash
curl "http://localhost:8000/api/transactions?type=expense&limit=20"
```

### Создать категорию

```bash
curl -X POST http://localhost:8000/api/categories \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Продукты",
    "type": "expense",
    "color": "#ef4444"
  }'
```

### Настройки (налоги)

```bash
curl http://localhost:8000/api/settings

curl -X PUT http://localhost:8000/api/settings \
  -H "Content-Type: application/json" \
  -d '{
    "tax_enabled": true,
    "tax_rate": 0.13
  }'
```

### Расчёт налога

```bash
curl "http://localhost:8000/api/taxes/calculate?from=2026-12-01&to=2026-12-31"
```

### Сводка за период

```bash
curl "http://localhost:8000/api/reports/summary?from=2026-12-01&to=2026-12-31"
```

## Структура проекта

```
ExpenseTracker/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI приложение + все эндпоинты
│   ├── database.py      # SQLAlchemy модели + инициализация БД
│   └── schemas.py       # Pydantic-схемы
├── static/
│   ├── index.html       # Frontend
│   ├── style.css        # Стили (тёмная тема)
│   └── app.js           # Логика интерфейса
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── api-plan.md          # Описание REST API
├── .gitignore
└── README.md
```

## API Endpoints

Полный план API — в файле [`api-plan.md`](api-plan.md).

| Метод  | Путь                        | Описание                    |
|--------|-----------------------------|-----------------------------|
| GET    | `/api/health`               | Проверка состояния          |
| GET    | `/api/transactions`         | Список транзакций           |
| POST   | `/api/transactions`         | Создать транзакцию          |
| GET    | `/api/transactions/{id}`    | Получить транзакцию         |
| PUT    | `/api/transactions/{id}`    | Обновить транзакцию         |
| DELETE | `/api/transactions/{id}`    | Удалить транзакцию          |
| GET    | `/api/categories`           | Список категорий            |
| POST   | `/api/categories`           | Создать категорию           |
| PUT    | `/api/categories/{id}`      | Обновить категорию          |
| DELETE | `/api/categories/{id}`      | Удалить категорию           |
| GET    | `/api/settings`             | Получить настройки          |
| PUT    | `/api/settings`             | Обновить настройки          |
| GET    | `/api/taxes/calculate`      | Расчёт налога за период     |
| GET    | `/api/reports/summary`      | Сводка за период            |
| GET    | `/`                         | Веб-интерфейс               |
| GET    | `/docs`                     | Swagger UI                  |

## Автор

Сделано для итогового проекта.