# Документация по тестированию

> **Тип:** техническая.
> **Аудитория:** разработчики, QA.
> **Цель:** объяснить, как устроены тесты, как их запускать и что именно они
> проверяют.

## 1. Два набора тестов

В проекте соседствуют два набора:

1. **Автотесты Практикума** ([`tests/test_bot.py`](../tests/test_bot.py)) —
   приёмочные проверки учебного задания [`homework.py`](../homework.py). Они
   намеренно строгие: проверяют имена функций, число аргументов, наличие
   docstring, строки в логах и корректную обработку ошибок.
2. **Тесты проекта** — покрывают новые модули Bot Watchdog: адаптеры
   источников, команды, планировщик и хранилище.

Оба набора запускаются одной командой `pytest`.

## 2. Структура тестов

| Файл | Назначение |
|------|-----------|
| [`tests/conftest.py`](../tests/conftest.py) | Настройка окружения, фикстуры, переменные-заглушки |
| [`tests/test_bot.py`](../tests/test_bot.py) | Автотесты Практикума для `homework.py` |
| [`tests/check_utils.py`](../tests/check_utils.py) | Утилиты и mock-объекты для тестов Практикума |
| [`tests/fixtures/fixture_data.py`](../tests/fixtures/fixture_data.py) | Pytest-фикстуры с тестовыми данными |
| [`tests/test_sources.py`](../tests/test_sources.py) | Адаптеры источников (валюты, погода, Практикум) |
| [`tests/test_commands.py`](../tests/test_commands.py) | Разбор и ответы команд |
| [`tests/test_scheduler.py`](../tests/test_scheduler.py) | Планировщик: edge-trigger, кулдаун, дедупликация |
| [`tests/test_storage.py`](../tests/test_storage.py) | SQLite-хранилище и персистентность |

## 3. Запуск тестов

Установите зависимости:

```bash
pip install -r requirements.txt
```

Запустите тесты из корня проекта:

```bash
pytest
```

Полезные варианты:

```bash
pytest -v                       # подробный вывод
pytest tests/test_scheduler.py  # только один файл
pytest -k "currency or weather" # тесты по имени
pytest tests/test_bot.py::TestHomework::test_docstrings   # один тест
```

Конфигурация в [`pytest.ini`](../pytest.ini): таймаут на тест — 2 секунды,
кэш отключён, вывод захвата скрыт. Флаг `-p no:lazy-fixture` отключает
несовместимый глобальный плагин `pytest-lazyfixture`, если он установлен в
окружении.

## 4. Что покрывают тесты проекта

| Файл | Проверяет |
|------|-----------|
| `test_sources.py` | `current()` и `evaluate()` валют и погоды, список кодов ЦБ РФ и резервный набор, `fetch()` Практикума |
| `test_commands.py` | `/now`, `/track` (валюта/погода/домашка), `/list`, `/unsubscribe`, справка `/help`, валидация ввода |
| `test_scheduler.py` | edge-trigger условия, повторное срабатывание после сброса, антифлаппинг-кулдаун, дедупликация событий по ключу |
| `test_storage.py` | добавление, список и отключение уведомлений; персистентность `last_sent` между перезапусками |

Внешние HTTP-запросы в тестах подменяются заглушками — реальная сеть не нужна.

## 5. Автотесты Практикума (детали)

### 5.1. Фикстуры (`fixture_data.py`)

| Фикстура | Что возвращает |
|----------|----------------|
| `homework_module` | Импортированный модуль `homework` |
| `random_timestamp` | Случайный Unix-timestamp в диапазоне `1000198000..1000198991` |
| `current_timestamp` | Текущий timestamp `int(datetime.now().timestamp())` |
| `random_message` | Случайная строка из 15 латинских букв |
| `data_with_new_hw_status` | Готовый ответ API с одной домашней работой в статусе `approved` |

### 5.2. Вспомогательные утилиты (`check_utils.py`)

| Инструмент | Назначение |
|------------|-----------|
| `check_function(scope, func_name, params_qty)` | Проверяет, что функция существует и принимает нужное число аргументов |
| `check_docstring(scope, func_name)` | Проверяет наличие docstring |
| `check_default_var_exists(scope, var_name)` | Проверяет наличие константы и что это не функция |
| `check_logging(caplog, level, message)` | Контекстный менеджер: проверяет появление лога нужного уровня |
| `MockResponseGET` | Заглушка HTTP-ответа: `.json()`, `.status_code`, `.raise_for_status()` |
| `MockTelegramBot` | Заглушка бота: запоминает `chat_id` и `text` |
| `BreakInfiniteLoop` | Исключение, чтобы прервать бесконечный цикл `main()` в тесте |
| `with_timeout(f)` | Декоратор-таймаут для защиты от зависаний `main()` |

### 5.3. Что проверяют тесты Практикума (по группам)

**Константы и настройка:**

| Тест | Проверяет |
|------|-----------|
| `test_homework_const` | Наличие констант, значения `RETRY_PERIOD` и `HOMEWORK_VERDICTS` |
| `test_bot_init_not_global` | Бот создаётся только внутри `main()`, не в глобальной области |
| `test_logger` | Логирование настроено через `logging.basicConfig()` или `getLogger()` |

**`get_api_answer`:** `test_request_call` (URL, `Authorization: OAuth`,
`from_date`), `test_get_api_answers` (возврат словаря),
`test_get_not_200_status_response` (коды 500 / 401 / 204),
`test_get_api_answer_with_request_exception` (перехват `RequestException`).

**`parse_status`:** `test_parse_status_with_expected_statuses`,
`test_parse_status_with_unknown_status`,
`test_parse_status_no_homework_name_key`.

**`check_response`:** `test_check_response`, `test_check_invalid_response`.

**Отправка и `main`:** `test_send_message`, `test_bot_initialized_in_main`,
`test_main_without_env_vars_raise_exception`, `test_main_send_request_to_api`,
`test_main_check_response_is_called`, `test_main_send_message_with_new_status`,
`test_main_log_response_whithout_homeworks`,
`test_main_send_message_with_telegram_exception`, `test_docstrings`.

## 6. Как тесты «прерывают» бесконечный цикл

`homework.py::main()` содержит `while True`, поэтому тесты подменяют
`time.sleep`:

```python
def sleep_to_interrupt(secs):
    caller = inspect.stack()[1].function
    if caller != 'main':
        old_sleep(secs)
        return
    assert secs == 600
    raise check_utils.BreakInfiniteLoop('break')
```

Так тест проверяет, что пауза равна 600 секундам, и не ждёт реального сна.

## 7. Линтинг

Стиль проверяет `flake8` (конфигурация в [`setup.cfg`](../setup.cfg)):
`filename = *.py`, исключены `tests/`, `venv/`, `env/`, `.venv/`, `data/`.

```bash
flake8 .
```

Игнорируются правила `W503`, `D100`, `D205`, `D401`. Максимальная
цикломатическая сложность — 10.

## 8. Типичные причины падения тестов

| Сообщение | Причина |
|-----------|---------|
| `Не найдена функция ...` | Функция переименована или удалена |
| `Функция ... должна принимать количество аргументов` | Изменена сигнатура функции |
| `Не изменяйте переменную RETRY_PERIOD` | Изменено значение константы |
| `Убедитесь, что в функции ... есть docstring` | Отсутствует docstring |
| `Проект работает некорректно, проверка прервана` | `time.sleep()` не выполняется в `while True`, либо код вне `if __name__ == "__main__"` |
| `AttributeError: 'CallSpec2' object has no attribute 'funcargs'` | Глобальный плагин `pytest-lazyfixture` несовместим; помогает `-p no:lazy-fixture` (уже в `pytest.ini`) |

Связанные документы: [Архитектура](./architecture.md), [API](./api.md).
