# Bot Watchdog

**Универсальный Telegram-бот для мониторинга: курсы валют и криптовалют,
погода и статусы домашних работ Практикума — в одном боте.**

[![CI/CD](https://github.com/PyStorm10x/homework-bot/actions/workflows/ci.yml/badge.svg)](https://github.com/PyStorm10x/homework-bot/actions/workflows/ci.yml)


## 🚀 Попробовать за 1 минуту

1. Откройте бота в Telegram: **[@staholos_bot](https://t.me/staholos_bot)**
   *(замените на ссылку своего бота)*.
2. Нажмите **/start**.
3. Введите **/now USD** — получите текущий курс доллара.

Никаких настроек, установки и токенов на вашей стороне не требуется —
всё уже работает на сервере.

![Экран /start](docs/img/start.png)

## Что умеет бот

- 💱 **Мгновенные значения:** `/now USD`, `/now BTC`, `/now погода Минск`.
- 🔔 **Уведомления:** `/track USD 90` — сообщит, когда доллар станет дороже 90 ₽;
  `/track погода Минск дождь` — когда пойдёт дождь.
- 📋 **Управление:** `/list` — активные уведомления, `/unsubscribe 3` — отключить.
- 🧠 **Умные уведомления:** не спамит — сообщает один раз при срабатывании
  условия и держит паузу против «мигающих» порогов.
- 💾 **Память:** уведомления и состояние переживают перезапуск (SQLite).
- 👤 **Личный чат:** каждому пользователю отвечает в его собственный чат.

## Скриншоты

| Старт | Курс | Уведомление | Погода |
|-------|------|----------|--------|
| ![Старт](docs/img/start.png) | ![Курс](docs/img/now-usd.png) | ![Подписка](docs/img/track.png) | ![Погода](docs/img/weather.png) |

> В `docs/img/` лежат сгенерированные мокапы диалога — замените их
> реальными скриншотами из Telegram.

## Команды

| Команда | Что делает | Пример |
|---------|------------|--------|
| `/start` | Приветствие и кнопки | `/start` |
| `/help` | Полная справка и список кодов валют ЦБ РФ | `/help` |
| `/now` | Мгновенное значение | `/now USD`, `/now погода Минск` |
| `/track` | Уведомление с условием | `/track USD 90`, `/track погода Минск дождь` |
| `/list` | Мои уведомления | `/list` |
| `/unsubscribe` | Отключить уведомление | `/unsubscribe 3` |

## Архитектура

Bot Watchdog построен вокруг **источников данных (адаптеров)**. Каждый
источник реализует интерфейс `DataSource` и отдаёт список событий `Event`.
Планировщик опрашивает подписки по расписанию, а команды обрабатываются
параллельно.

```mermaid
graph LR
    TG[Telegram] <--> BOT[bot.py]
    BOT --> CMD[commands.py]
    BOT --> SCH[scheduler.py]
    CMD --> ST[storage.py - SQLite]
    SCH --> ST
    CMD --> SRC[sources - адаптеры]
    SCH --> SRC
    SRC --> P[practicum.py]
    SRC --> C[currency.py]
    SRC --> W[weather.py]
    P --> PA[API Практикум]
    C --> CA[ЦБ РФ и CoinGecko]
    W --> WA[Open-Meteo]
```

Источники бывают двух режимов:

- **stream** — дискретные события с дедупликацией по ключу (домашка);
- **condition** — пороговые условия с edge-trigger и антифлаппинг-кулдауном
  (валюты, погода).

Подробнее: [архитектура](docs/architecture.md), [API и интерфейсы](docs/api.md),
[ADR](docs/adr/README.md).

## Для разработчика

### Запуск локально

```bash
git clone <ссылка на репозиторий>
cd homework-bot
python -m venv venv
source venv/Scripts/activate      # Windows; на Linux: source venv/bin/activate
pip install -r requirements.txt
```

Создайте `.env` в корне проекта — обязателен только `TELEGRAM_TOKEN`:

```
TELEGRAM_TOKEN=токен_бота_от_BotFather
# Необязательные источники и настройки:
PRACTICUM_TOKEN=токен_практикума
OWNER_CHAT_ID=ваш_chat_id
POLL_INTERVAL=600
DEMO_MODE=false
NOTIFY_COOLDOWN=3600
```

Запуск:

```bash
python bot.py
```

### Переменные окружения

| Переменная | Обязательна | По умолчанию | Назначение |
|------------|-------------|--------------|------------|
| `TELEGRAM_TOKEN` | **да** | — | Токен бота от `@BotFather` |
| `PRACTICUM_TOKEN` | нет | — | Токен Практикума; без него источник отключён |
| `OWNER_CHAT_ID` | нет | — | Чат владельца для уведомлений о домашках |
| `POLL_INTERVAL` | нет | `600` | Интервал опроса уведомлений, секунды |
| `DEMO_MODE` | нет | `false` | Если `true`, интервал становится `60` секунд |
| `NOTIFY_COOLDOWN` | нет | `3600` | Пауза между уведомлениями по одному условию |
| `DB_PATH` | нет | `data/bot.db` | Путь к файлу SQLite |

### Как добавить новый источник (три шага)

1. Создайте модуль в `sources/` — наследник `DataSource` из
   [`sources/base.py`](sources/base.py), реализуйте `fetch()` и задайте `mode`.
2. Зарегистрируйте класс в словаре `SOURCE_TYPES` в
   [`sources/__init__.py`](sources/__init__.py).
3. При необходимости добавьте разбор команды в
   [`commands.py`](commands.py) для `/now` и `/track`.

### Тесты и линтер

```bash
flake8 .
pytest
```

### Docker

```bash
docker compose up -d
```

Конфигурация: [`Dockerfile`](Dockerfile), [`docker-compose.yml`](docker-compose.yml).
На сервере переменные окружения берутся из `.env`; состояние SQLite хранится
в именованном томе `bot_data`.

### CI/CD

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) на каждый push и PR
запускает `flake8` и `pytest`, а по push в `main` собирает образ, публикует его
в GHCR и деплоит на сервер по SSH. Секреты: `SSH_HOST`, `SSH_USER`, `SSH_KEY`.

## История проекта

Проект начался как учебный бот Практикума
([`homework.py`](homework.py)): он опрашивал API «Практикум.Домашка» и слал
уведомления об изменении статуса работы. Затем он перерос в расширяемую
систему мониторинга Bot Watchdog: появились адаптеры источников, командный
интерфейс, подписки и хранилище состояния. Первый источник сохранён как
адаптер [`sources/practicum.py`](sources/practicum.py) — с полной обратной
совместимостью и зелёными тестами Практикума.

## Лицензия

См. [LICENSE](LICENSE).
