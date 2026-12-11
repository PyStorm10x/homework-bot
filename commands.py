"""Команды бота Bot Watchdog: разбор ввода и формирование ответов."""

import logging

from exceptions import HomeworkBotError
from messages import (
    HOMEWORK_FOR_OWNER_ONLY,
    HOMEWORK_UNAVAILABLE,
    help_text,
)
from sources import build_source

logger = logging.getLogger(__name__)

WEATHER_WORDS = ('погода', 'weather')
HOMEWORK_WORDS = ('домашка', 'домашку', 'homework', 'practicum')
CONDITIONS = ('дождь', 'снег', 'гроза', 'ясно', 'облачно')
DIRECTIONS = {
    'выше': 'above',
    'больше': 'above',
    'ниже': 'below',
    'меньше': 'below',
}


class CommandError(HomeworkBotError):
    """Некорректный ввод пользователя в команде."""


def now_answer(arguments):
    """Формирует мгновенный ответ для команды /now."""
    source_type, params = _parse_now(arguments)
    source = build_source(source_type, params)
    return source.current(params)


def help_answer():
    """Формирует справку /help со списком доступных кодов валют."""
    try:
        source = build_source('currency')
        codes = source.available_codes()
    except Exception as error:
        logger.error('Не удалось получить список валют: %s', error)
        codes = []
    return help_text(codes)


def create_subscription(storage, chat_id, arguments, config):
    """Создаёт уведомление и возвращает подтверждение."""
    source_type, params = _parse_track(arguments, chat_id, config)
    sub_id = storage.add_subscription(chat_id, source_type, params)
    return 'Готово! Уведомление №{0} создано.\n{1}'.format(
        sub_id, describe_subscription(source_type, params)
    )


def list_answer(storage, chat_id):
    """Возвращает список уведомлений пользователя."""
    subscriptions = storage.list_subscriptions(chat_id)
    if not subscriptions:
        return 'У вас пока нет уведомлений.\nПример: /track USD 90'
    lines = ['Ваши уведомления:']
    for sub in subscriptions:
        lines.append('№{0} — {1}'.format(
            sub['id'],
            describe_subscription(sub['source_type'], sub['params']),
        ))
    return '\n'.join(lines)


def unsubscribe_answer(storage, chat_id, arguments):
    """Отключает уведомление пользователя по номеру."""
    if not arguments:
        raise CommandError('Укажите номер уведомления. Пример: /unsubscribe 3')
    try:
        sub_id = int(arguments[0])
    except ValueError:
        raise CommandError(
            'Номер уведомления — это число. Пример: /unsubscribe 3'
        )
    if storage.deactivate_subscription(chat_id, sub_id):
        return 'Уведомление №{0} отключено.'.format(sub_id)
    raise CommandError(
        'Уведомление №{0} не найдено. Посмотреть список: /list'.format(sub_id)
    )


def describe_subscription(source_type, params):
    """Описывает уведомление человеческим языком."""
    if source_type == 'currency':
        word = 'дороже' if params['direction'] == 'above' else 'дешевле'
        return 'Уведомлю, когда {0} станет {1} {2}.'.format(
            params['code'], word, params['threshold']
        )
    if source_type == 'weather':
        return 'Уведомлю, когда в городе {0} будет «{1}».'.format(
            params['city'], params['condition']
        )
    return 'Уведомлю о новых статусах проверки домашек.'


def _parse_now(arguments):
    """Разбирает аргументы команды /now."""
    if not arguments:
        raise CommandError('Укажите, что показать. Пример: /now USD')
    first = arguments[0].lower()
    if first in WEATHER_WORDS:
        city = ' '.join(arguments[1:]).strip()
        if not city:
            raise CommandError('Укажите город. Пример: /now погода Минск')
        return 'weather', {'city': city}
    return 'currency', {'code': first.upper()}


def _parse_track(arguments, chat_id, config):
    """Разбирает аргументы команды /track."""
    if not arguments:
        raise CommandError(
            'Укажите, за чем следить. Пример: /track USD 90'
        )
    first = arguments[0].lower()
    if first in HOMEWORK_WORDS:
        return _parse_homework(chat_id, config)
    if first in WEATHER_WORDS:
        return _parse_weather(arguments)
    return _parse_currency(arguments)


def _parse_homework(chat_id, config):
    """Проверяет право на уведомление по домашка-источнику."""
    if not config.has_practicum:
        raise CommandError(HOMEWORK_UNAVAILABLE)
    if str(chat_id) != str(config.owner_chat_id):
        raise CommandError(HOMEWORK_FOR_OWNER_ONLY)
    return 'homework', {}


def _parse_weather(arguments):
    """Разбирает уведомление на погодное условие."""
    if len(arguments) < 3:
        raise CommandError(
            'Формат: /track погода Город условие. '
            'Пример: /track погода Минск дождь'
        )
    condition = arguments[-1].lower()
    if condition not in CONDITIONS:
        raise CommandError(
            'Условие может быть: {0}. Пример: /track погода Минск дождь'
            .format(', '.join(CONDITIONS))
        )
    city = ' '.join(arguments[1:-1]).strip()
    if not city:
        raise CommandError('Укажите город. Пример: /track погода Минск дождь')
    return 'weather', {'city': city, 'condition': condition}


def _parse_currency(arguments):
    """Разбирает уведомление на порог курса валюты."""
    code = arguments[0].upper()
    if len(arguments) < 2:
        raise CommandError(
            'Укажите порог. Пример: /track {0} 90'.format(code)
        )
    threshold = _parse_threshold(arguments[1])
    direction = 'above'
    if len(arguments) >= 3:
        direction = DIRECTIONS.get(arguments[2].lower())
        if direction is None:
            raise CommandError(
                'Направление: «выше» или «ниже». '
                'Пример: /track USD 90 ниже'
            )
    return 'currency', {
        'code': code,
        'threshold': threshold,
        'direction': direction,
    }


def _parse_threshold(raw):
    """Преобразует строку порога в число."""
    try:
        return float(str(raw).replace(',', '.'))
    except ValueError:
        raise CommandError(
            'Порог должен быть числом. Пример: /track USD 90'
        )
