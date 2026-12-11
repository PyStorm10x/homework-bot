# Документация по API и интерфейсам

> **Тип:** API / интерфейсов.
> **Аудитория:** разработчики, интеграторы, тестировщики.
> **Цель:** зафиксировать методы, параметры, ответы и ошибки всех интерфейсов —
> как внешних, так и внутренних.

Документ описывает три группы интерфейсов:

1. **Внешний API Практикума** — что бот вызывает «наружу».
2. **Внутренний API модуля** — публичные функции [`homework.py`](../homework.py),
   которые можно переиспользовать и тестировать.
3. **Конфигурация** — переменные окружения и константы.

---

## Часть A. Внешний API Практикум.Домашка

### A.1. Получение статусов домашних работ

Возвращает список домашних работ и их статусов, изменённых после указанной даты.

| Свойство | Значение |
|----------|----------|
| Метод | `GET` |
| URL | `https://practicum.yandex.ru/api/user_api/homework_statuses/` |
| Аутентификация | HTTP-заголовок `Authorization: OAuth <PRACTICUM_TOKEN>` |
| Формат | JSON |

**Параметры запроса (query string):**

| Параметр | Тип | Обязательный | Описание |
|----------|-----|--------------|----------|
| `from_date` | int (Unix timestamp, секунды) | да | Начало периода. Возвращаются работы, изменённые после этой даты |

**Пример запроса:**

```http
GET /api/user_api/homework_statuses/?from_date=1700000000 HTTP/1.1
Host: practicum.yandex.ru
Authorization: OAuth <PRACTICUM_TOKEN>
```

**Пример успешного ответа (200 OK):**

```json
{
  "homeworks": [
    {
      "id": 777777777,
      "homework_name": "hw42.zip",
      "status": "approved",
      "reviewer_comment": "Принято!",
      "date_updated": "2021-04-11T10:31:09Z",
      "lesson_name": "Проект спринта: Деплой бота"
    }
  ],
  "current_date": 1700000600
}
```

**Поля ответа:**

| Поле | Тип | Описание |
|------|-----|----------|
| `homeworks` | `list[object]` | Список домашних работ с изменившимся статусом |
| `current_date` | `int` | Серверная метка времени — используется как следующий `from_date` |
| `homeworks[].homework_name` | `str` | Имя файла домашней работы |
| `homeworks[].status` | `str` | Статус проверки (см. таблицу ниже) |
| `homeworks[].reviewer_comment` | `str` | Комментарий ревьюера |
| `homeworks[].date_updated` | `str` | Дата последнего обновления (ISO 8601) |
| `homeworks[].lesson_name` | `str` | Название урока/спринта |

**Известные значения `status`:**

| Статус | Текст уведомления |
|--------|-------------------|
| `approved` | Работа проверена: ревьюеру всё понравилось. Ура! |
| `reviewing` | Работа взята на проверку ревьюером. |
| `rejected` | Работа проверена: у ревьюера есть замечания. |

**Возможные коды ответа:**

| Код | Значение | Поведение бота |
|-----|----------|----------------|
| `200 OK` | Успех | Парсит JSON |
| `401 Unauthorized` | Неверный/просроченный токен | Бросает `EndpointNotFoundError` |
| `204 No Content` | Пустой ответ | Бросает `EndpointNotFoundError` (не 200) |
| `5xx` | Ошибка сервера | Бросает `EndpointNotFoundError` |

> ⚠️ Бот считает **любой** код, кроме `200 OK`, ошибкой и логирует инцидент.

---

## Часть B. Внутренний API модуля `homework.py`

### B.1. `check_tokens()`

Проверяет наличие всех обязательных переменных окружения.

```python
def check_tokens() -> bool:
    ...
```

| | |
|---|---|
| **Параметры** | нет |
| **Возвращает** | `True` — если все три токена заданы; иначе `False` |
| **Побочные эффекты** | Логирует `CRITICAL` по каждой отсутствующей переменной |
| **Исключения** | не бросает |

Проверяемые переменные: `PRACTICUM_TOKEN`, `TELEGRAM_TOKEN`, `TELEGRAM_CHAT_ID`.

---

### B.2. `send_message(bot, message)`

Отправляет текстовое сообщение в Telegram-чат.

```python
def send_message(bot, message) -> None:
    ...
```

| | |
|---|---|
| **Параметры** | `bot` — экземпляр `telebot.TeleBot`; `message` (`str`) — текст |
| **Возвращает** | `None` |
| **Побочные эффекты** | Вызывает `bot.send_message(chat_id=TELEGRAM_CHAT_ID, text=message)` |
| **Логирование** | `DEBUG` при успехе, `ERROR` при сбое |
| **Исключения** | не пробрасывает — ошибки отправки перехватываются и логируются |

> Функция намеренно «глотает» исключения: сбой доставки не должен ронять бота.

---

### B.3. `get_api_answer(timestamp)`

Выполняет запрос к API Практикума и возвращает декодированный JSON.

```python
def get_api_answer(timestamp) -> dict:
    ...
```

| | |
|---|---|
| **Параметры** | `timestamp` (`int`/`str`) — значение `from_date` |
| **Возвращает** | `dict` — распарсенный ответ API |
| **Побочные эффекты** | HTTP-запрос `GET`; логирует `INFO` о запросе |

**Исключения:**

| Исключение | Когда возникает |
|------------|-----------------|
| `APIResponseError` | `requests.RequestException` — сетевой сбой |
| `EndpointNotFoundError` | `response.status_code != 200` |
| `JSONDecodeError` | Тело ответа не является валидным JSON |

---

### B.4. `check_response(response)`

Валидирует структуру ответа API и извлекает список домашних работ.

```python
def check_response(response) -> list:
    ...
```

| | |
|---|---|
| **Параметры** | `response` (`dict`) — ответ из `get_api_answer` |
| **Возвращает** | `list` — значение ключа `homeworks` |
| **Логирование** | `DEBUG`, если список пуст |

**Исключения:**

| Исключение | Условие |
|------------|---------|
| `APITypeError` | `response` — не словарь |
| `MissingKeyError` | В ответе нет ключа `homeworks` |
| `APITypeError` | `homeworks` — не список |

---

### B.5. `parse_status(homework)`

Преобразует данные одной домашней работы в текст уведомления.

```python
def parse_status(homework) -> str:
    ...
```

| | |
|---|---|
| **Параметры** | `homework` (`dict`) — элемент списка `homeworks` |
| **Возвращает** | `str` вида `Изменился статус проверки работы "<name>". <verdict>` |

**Исключения:**

| Исключение | Условие |
|------------|---------|
| `MissingKeyError` | Нет ключа `homework_name` или `status` |
| `UnexpectedStatusError` | `status` не входит в `HOMEWORK_VERDICTS` |

**Пример:**

```python
>>> parse_status({'homework_name': 'hw42.zip', 'status': 'approved'})
'Изменился статус проверки работы "hw42.zip". Работа проверена: ревьюеру всё понравилось. Ура!'
```

---

### B.6. `main()`

Основной цикл работы бота: опрос API, анализ, отправка, пауза.

```python
def main() -> None:
    ...
```

| | |
|---|---|
| **Параметры** | нет |
| **Возвращает** | не возвращает (бесконечный цикл) |
| **Побочные эффекты** | Создаёт `TeleBot`, шлёт сообщения, спит `RETRY_PERIOD` |
| **Завершение** | `sys.exit(1)`, если `check_tokens()` вернул `False` |

**Логика дедупликации сообщений:** `main` хранит словарь
`last_sent = {'status': None, 'error': None}` и отправляет сообщение только
если оно отличается от последнего отправленного в соответствующей категории.
Это защищает от повторяющегося спама.

---

## Часть C. Модель исключений (`exceptions.py`)

```mermaid
classDiagram
    Exception <|-- HomeworkBotError
    HomeworkBotError <|-- EndpointNotFoundError
    HomeworkBotError <|-- APIResponseError
    HomeworkBotError <|-- UnexpectedStatusError
    HomeworkBotError <|-- MissingKeyError
    HomeworkBotError <|-- APITypeError
    APIResponseError <|-- JSONDecodeError
    KeyError <|-- MissingKeyError
    TypeError <|-- APITypeError
```

| Исключение | Базовый класс | Смысл |
|------------|---------------|-------|
| `HomeworkBotError` | `Exception` | Базовое исключение проекта |
| `EndpointNotFoundError` | `HomeworkBotError` | Эндпоинт недоступен / код ≠ 200 |
| `APIResponseError` | `HomeworkBotError` | Сбой запроса или некорректный ответ |
| `UnexpectedStatusError` | `HomeworkBotError` | Недокументированный статус домашки |
| `MissingKeyError` | `HomeworkBotError`, `KeyError` | Нет ожидаемого ключа |
| `APITypeError` | `HomeworkBotError`, `TypeError` | Тип данных не соответствует контракту |
| `JSONDecodeError` | `APIResponseError` | Тело ответа не декодируется как JSON |

> `MissingKeyError` наследует `KeyError`, а `APITypeError` — `TypeError`, чтобы
> сохранить совместимость с привычными обработчиками и автотестами.

---

## Часть D. Конфигурация

### D.1. Переменные окружения (`.env`)

| Переменная | Тип | Обязательна | По умолчанию | Описание |
|------------|-----|-------------|--------------|----------|
| `TELEGRAM_TOKEN` | `str` | **да** | — | Токен бота от `@BotFather` |
| `PRACTICUM_TOKEN` | `str` | нет | — | Токен API Практикума; без него источник `homework` отключён |
| `OWNER_CHAT_ID` | `str` | нет | — | Чат владельца для уведомлений о домашках |
| `POLL_INTERVAL` | `int` | нет | `600` | Интервал опроса подписок, секунды |
| `DEMO_MODE` | `bool` | нет | `false` | Если `true`, интервал опроса становится `60` секунд |
| `NOTIFY_COOLDOWN` | `int` | нет | `3600` | Антифлаппинг-кулдаун для condition-подписок |
| `DB_PATH` | `str` | нет | `data/bot.db` | Путь к файлу SQLite |
| `TELEGRAM_CHAT_ID` | `str`/`int` | нет | — | Только для legacy-режима [`homework.py`](../homework.py) |

Загружаются через `python-dotenv` (`load_dotenv()`) в [`homework.py`](../homework.py:24).

### D.2. Константы модуля

| Константа | Значение | Назначение |
|-----------|----------|------------|
| `RETRY_PERIOD` | `600` | Пауза между опросами API, секунды |
| `ENDPOINT` | `https://practicum.yandex.ru/api/user_api/homework_statuses/` | URL API |
| `HEADERS` | `{'Authorization': f'OAuth {PRACTICUM_TOKEN}'}` | Заголовки запроса |
| `HOMEWORK_VERDICTS` | `dict` | Маппинг статус → текст уведомления |
| `REQUIRED_HOMEWORK_KEYS` | `('homework_name', 'status')` | Обязательные ключи домашки |

### D.3. Конфигурация логирования

| Параметр | Значение |
|----------|----------|
| Формат | `%(asctime)s - %(name)s - %(levelname)s - %(message)s` |
| Уровень | `DEBUG` |
| Файл | `homework_bot.log` |
| Ротация | `maxBytes=50_000_000` (50 МБ), `backupCount=5` |
| Кодировка | `utf-8` |
| Дополнительно | `urllib3` понижен до `WARNING` |

---

## Часть E. Диаграмма вызовов (обзор)

```mermaid
graph TD
    main --> check_tokens
    main --> get_api_answer
    main --> check_response
    main --> parse_status
    main --> send_message
    get_api_answer -->|requests.get| PracticumAPI[(API Практикума)]
    send_message -->|bot.send_message| TelegramAPI[(Telegram Bot API)]
    get_api_answer -.->|APIResponseError / EndpointNotFoundError / JSONDecodeError| main
    check_response -.->|APITypeError / MissingKeyError| main
    parse_status -.->|MissingKeyError / UnexpectedStatusError| main
```

## Часть F. Контракт источника данных (адаптеры)

### F.1. `Event`

Неизменяемая запись о событии источника.

```python
@dataclass(frozen=True)
class Event:
    source: str
    key: str
    text: str
    created_at: datetime
```

| Поле | Тип | Описание |
|------|-----|----------|
| `source` | `str` | Имя источника (например, `practicum`) |
| `key` | `str` | Уникальный идентификатор события для дедупликации |
| `text` | `str` | Готовый текст уведомления |
| `created_at` | `datetime` | Время создания (UTC, проставляется автоматически) |

---

### F.2. `DataSource`

Абстрактный источник данных
([`sources/base.py`](../sources/base.py)).

```python
class DataSource(ABC):
    name: str = 'unknown'
    source_type: str = 'unknown'
    mode: str = 'condition'

    @abstractmethod
    def fetch(self) -> list[Event]:
        ...

    def current(self, params) -> str:
        ...

    def evaluate(self, params) -> str | None:
        ...
```

| Метод | Контракт |
|-------|----------|
| `fetch()` | Возвращает `list[Event]` — текущие события источника. Обязателен |
| `current(params)` | Мгновенное значение для команды `/now`. Возвращает `str` |
| `evaluate(params)` | Условие подписки: `str` при выполнении, `None` иначе |

---

### F.3. Режимы источника (`mode`)

| Режим | Дедупликация | Примеры | Поведение планировщика |
|-------|--------------|---------|------------------------|
| `stream` | По `Event.key` в таблице `last_sent` (per-user) | `homework` | Шлёт каждое новое событие один раз |
| `condition` | Edge-trigger + кулдаун `NOTIFY_COOLDOWN` | `currency`, `weather` | Шлёт при переходе условия в «истину» |

---

### F.4. Реализованные адаптеры

| Модуль | `source_type` | `mode` | Внешний API |
|--------|---------------|--------|-------------|
| [`sources/practicum.py`](../sources/practicum.py) | `homework` | `stream` | Практикум.Домашка |
| [`sources/currency.py`](../sources/currency.py) | `currency` | `condition` | ЦБ РФ, CoinGecko |
| [`sources/weather.py`](../sources/weather.py) | `weather` | `condition` | Open-Meteo |

**Исключения адаптеров** ([`exceptions.py`](../exceptions.py)):

| Исключение | Когда возникает |
|------------|-----------------|
| `APIResponseError` | Сетевой сбой при запросе |
| `EndpointNotFoundError` | Код ответа ≠ 200 |
| `JSONDecodeError` | Тело ответа не является валидным JSON |
| `SourceDataError` | Структура данных источника не соответствует ожиданиям |

---

## Часть G. Команды бота

| Команда | Пример | Ответ бота |
|---------|--------|------------|
| `/start` | `/start` | Приветствие + inline-кнопки (Курсы, Погода, Домашка) |
| `/help` | `/help` | Справка с разделами и списком кодов валют ЦБ РФ |
| `/now` | `/now USD` | `Курс USD: 90.00 ₽` |
| `/now` | `/now BTC` | `Курс BTC: 42000.00 $` |
| `/now` | `/now погода Минск` | `Минск: +5 °C, небольшой дождь.` |
| `/track` | `/track USD 90` | Подписка на порог «выше» (по умолчанию) |
| `/track` | `/track USD 90 ниже` | Подписка на порог «ниже» |
| `/track` | `/track погода Минск дождь` | Подписка на погодное условие |
| `/track` | `/track домашка` | Только для `OWNER_CHAT_ID`, иначе дружелюбный отказ |
| `/list` | `/list` | Список активных уведомлений пользователя |
| `/unsubscribe` | `/unsubscribe 3` | Отключение уведомления №3 |

Некорректный ввод возвращает подсказку с примером (исключение
[`CommandError`](../commands.py) перехватывается в [`bot.py`](../bot.py)).

---

Связанные документы: [Архитектура](./architecture.md), [Тестирование](./testing.md).
