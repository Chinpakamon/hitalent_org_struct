# Organization Structure API

FastAPI-сервис для управления организационной структурой: подразделениями, сотрудниками, деревом вложенности, перемещением и удалением подразделений.

## Стек

- FastAPI
- SQLAlchemy ORM
- PostgreSQL
- Alembic
- Docker / docker-compose
- pytest

## Архитектура

Проект разделён по уровням ответственности:

- `app/api/` — HTTP-роутеры FastAPI.
- `app/schemas/` — Pydantic-схемы входных и выходных данных.
- `app/services/` — бизнес-логика и ограничения домена.
- `app/repositories/` — работа с БД через SQLAlchemy ORM.
- `app/models/` — ORM-модели.
- `app/db/` — подключение к БД и dependency для сессии.
- `alembic/` — миграции БД.
- `tests/` — pytest-тесты.

## Запуск через Docker Compose

```bash
docker-compose up --build
```

При старте контейнер API автоматически выполняет миграции:

```bash
alembic upgrade head
```

API будет доступен по адресу:

- Swagger UI: <http://localhost:8000/docs>
- OpenAPI JSON: <http://localhost:8000/openapi.json>
- Healthcheck: <http://localhost:8000/health>

## Основные эндпоинты

### Создать подразделение

```http
POST /departments/
```

```json
{
  "name": "Engineering",
  "parent_id": null
}
```

### Создать сотрудника в подразделении

```http
POST /departments/{id}/employees/
```

```json
{
  "full_name": "Ivan Ivanov",
  "position": "Backend Engineer",
  "hired_at": "2026-05-15"
}
```

### Получить подразделение с сотрудниками и поддеревом

```http
GET /departments/{id}?depth=2&include_employees=true
```

`depth` ограничен диапазоном `0..5`, по умолчанию `1`.

### Обновить подразделение / переместить в другое

```http
PATCH /departments/{id}
```

```json
{
  "name": "Platform",
  "parent_id": 1
}
```

Для переноса в корень передайте `"parent_id": null`.

### Удалить подразделение каскадно

```http
DELETE /departments/{id}?mode=cascade
```

Удаляет подразделение, дочерние подразделения и сотрудников каскадно на уровне ORM/БД.

### Удалить подразделение с переводом сотрудников

```http
DELETE /departments/{id}?mode=reassign&reassign_to_department_id=2
```

Сотрудники удаляемого подразделения переводятся в `reassign_to_department_id`, а непосредственные дочерние подразделения поднимаются на уровень родителя удаляемого подразделения.

## Валидация и бизнес-правила

- Нельзя создать сотрудника в несуществующем подразделении.
- `name`, `full_name`, `position` триммятся и не могут быть пустыми.
- Длина текстовых полей ограничена `1..200`.
- Названия подразделений уникальны в пределах одного родителя.
- Нельзя сделать подразделение родителем самого себя.
- Нельзя создать цикл в дереве подразделений.
- Глубина дерева в ответе ограничена значением `5`.

## Локальные команды

Установка зависимостей:

```bash
pip install -r requirements.txt
```

Запуск тестов:

```bash
pytest
```

или из корня проекта

```bash
python -m pytest -vvvvx
```

Ручной запуск миграций:

```bash
alembic upgrade head
```
