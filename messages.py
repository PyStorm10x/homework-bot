"""Дружелюбные тексты бота Bot Watchdog.

Тексты с разметкой используют HTML-теги <b> и <code> и отправляются
с parse_mode='HTML'.
"""

DEFAULT_CITY = 'Минск'

START = (
    'Привет! Я <b>Bot Watchdog</b> — слежу за тем, что важно, '
    'и присылаю уведомления.\n\n'
    '<b>Что я умею прямо сейчас:</b>\n'
    '• 💱 Курсы валют и крипты — <code>/now USD</code> '
    '(любая валюта: EUR, CNY, BTC…)\n'
    '• 🌤 Погода — <code>/now погода Минск</code> (любой город)\n'
    '• 🔔 Уведомления:\n'
    '     <code>/track USD 90</code> — сообщу о курсе\n'
    '     <code>/track погода Минск дождь</code> — сообщу о погоде\n\n'
    'Погодные условия на выбор: дождь, снег, гроза, ясно, облачно.\n'
    'Список кодов валют — в /help'
)

HELP_INTRO = (
    '🤖 <b>Bot Watchdog</b> на связи!\n\n'
    'Слежу за курсами, погодой и дома́шками и присылаю уведомления '
    'в этот чат.'
)

HELP_CURRENCY = (
    '\n\n💱 <b>Курсы валют и крипты</b>\n'
    '<code>/now USD</code> — курс доллара\n'
    '<code>/now BTC</code> — цена биткоина\n'
    '<code>/track USD 90</code> — уведомлю, когда станет дороже 90 ₽\n'
    '<code>/track USD 90 ниже</code> — уведомлю, когда станет дешевле\n\n'
    'Коды ЦБ РФ: {codes}\n'
    'Крипта: BTC, ETH'
)

HELP_WEATHER = (
    '\n\n🌤 <b>Погода</b>\n'
    '<code>/now погода Минск</code> — погода в городе\n'
    '<code>/track погода Минск дождь</code> — уведомлю о дожде\n'
    'Условия: дождь, снег, гроза, ясно, облачно'
)

HELP_MANAGE = (
    '\n\n🔔 <b>Уведомления</b>\n'
    '<code>/list</code> — мои уведомления\n'
    '<code>/unsubscribe 3</code> — отключить уведомление №3'
)

HELP_HOMEWORK = (
    '\n\n📚 <b>Домашка</b>\n'
    'Уведомления о статусах проверки домашек Практикума '
    '(для автора бота).'
)

HELP_FOOTER = (
    '\n\nПодсказка: порог по умолчанию сравнивается как «выше».'
)

DEFAULT_CODES_HINT = 'USD, EUR, CNY, GBP, JPY'

GENERIC_ERROR = (
    'Что-то пошло не так, попробуйте позже. '
    'Если не сработает — введите /help.'
)

HOMEWORK_FOR_OWNER_ONLY = (
    '«Домашка» — личная функция автора бота. '
    'А вы можете следить за курсами и погодой: /track USD 90'
)

HOMEWORK_UNAVAILABLE = 'Эта функция сейчас недоступна.'


def help_text(codes):
    """Собирает расширенную подсказку /help со списком кодов валют."""
    codes_line = ', '.join(codes) if codes else DEFAULT_CODES_HINT
    return (
        HELP_INTRO
        + HELP_CURRENCY.format(codes=codes_line)
        + HELP_WEATHER
        + HELP_MANAGE
        + HELP_HOMEWORK
        + HELP_FOOTER
    )
