"""Бот-ассистент для отслеживания статусов домашних работ Яндекс.Практикум."""

import json
import logging
import os
import sys
import time
from http import HTTPStatus

import requests
import telebot
from dotenv import load_dotenv

from exceptions import (
    APIResponseError,
    APITypeError,
    EndpointNotFoundError,
    JSONDecodeError,
    MissingKeyError,
    UnexpectedStatusError,
)
from logging_conf import create_logger

load_dotenv()

PRACTICUM_TOKEN = os.getenv('PRACTICUM_TOKEN')
TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')

RETRY_PERIOD = 600
ENDPOINT = 'https://practicum.yandex.ru/api/user_api/homework_statuses/'
HEADERS = {'Authorization': f'OAuth {PRACTICUM_TOKEN}'}

HOMEWORK_VERDICTS = {
    'approved': 'Работа проверена: ревьюеру всё понравилось. Ура!',
    'reviewing': 'Работа взята на проверку ревьюером.',
    'rejected': 'Работа проверена: у ревьюера есть замечания.',
}

logging.basicConfig(
    level=logging.DEBUG,
    stream=sys.stdout,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
)

logging.getLogger('urllib3').setLevel(logging.WARNING)

logger = create_logger(__name__)


def check_tokens():
    """Проверяет доступность обязательных переменных окружения."""
    required_vars = (
        ('PRACTICUM_TOKEN', PRACTICUM_TOKEN),
        ('TELEGRAM_TOKEN', TELEGRAM_TOKEN),
        ('TELEGRAM_CHAT_ID', TELEGRAM_CHAT_ID),
    )
    tokens_available = True
    for name, value in required_vars:
        if not value:
            logger.critical(
                f'Отсутствует обязательная переменная окружения: {name!r}'
            )
            tokens_available = False
    return tokens_available


def send_message(bot, message):
    """Отправляет сообщение в Telegram-чат, заданный TELEGRAM_CHAT_ID."""
    try:
        bot.send_message(chat_id=TELEGRAM_CHAT_ID, text=message)
        logger.debug(f'Бот отправил сообщение "{message}"')
    except Exception as error:
        logger.error(f'Сбой при отправке сообщения в Telegram: {error}')


def get_api_answer(timestamp):
    """Делает запрос к эндпоинту API-сервиса Практикум Домашка."""
    payload = {'from_date': timestamp}
    logger.info(
        f'Отправлен запрос к эндпоинту {ENDPOINT} с from_date={timestamp}.'
    )
    try:
        response = requests.get(url=ENDPOINT, headers=HEADERS, params=payload)
    except requests.RequestException as error:
        raise APIResponseError(
            f'Сбой при запросе к эндпоинту {ENDPOINT}: {error}'
        )
    if response.status_code != HTTPStatus.OK:
        raise EndpointNotFoundError(
            f'Эндпоинт {ENDPOINT} недоступен. '
            f'Код ответа API: {response.status_code}'
        )
    try:
        return response.json()
    except json.JSONDecodeError as error:
        raise JSONDecodeError(
            f'Не удалось декодировать ответ API: {error}'
        ) from error


def check_response(response):
    """Проверяет ответ API на соответствие документации."""
    if not isinstance(response, dict):
        raise APITypeError(
            'В ответе API пришёл объект типа '
            f'{type(response).__name__} вместо словаря.'
        )
    if 'homeworks' not in response:
        raise MissingKeyError(
            'В ответе API домашки отсутствует ключ "homeworks".'
        )
    homeworks = response['homeworks']
    if not isinstance(homeworks, list):
        raise APITypeError(
            'В ответе API домашки под ключом "homeworks" пришёл объект типа '
            f'{type(homeworks).__name__} вместо списка.'
        )
    return homeworks


def parse_status(homework):
    """Извлекает из информации о домашней работе её статус."""
    if 'homework_name' not in homework:
        raise MissingKeyError(
            'В ответе API домашки отсутствует ключ "homework_name".'
        )
    if 'status' not in homework:
        raise MissingKeyError(
            'В ответе API домашки отсутствует ключ "status".'
        )
    status = homework['status']
    if status not in HOMEWORK_VERDICTS:
        raise UnexpectedStatusError(
            'В ответе API домашки обнаружен недокументированный '
            f'статус: {status}.'
        )
    homework_name = homework['homework_name']
    verdict = HOMEWORK_VERDICTS[status]
    return (
        f'Изменился статус проверки работы "{homework_name}". {verdict}'
    )


def main():
    """Основная логика работы бота."""
    if not check_tokens():
        logger.critical('Программа принудительно остановлена.')
        sys.exit(1)

    logger.info('Бот запущен, интервал опроса API: %s секунд.', RETRY_PERIOD)
    bot = telebot.TeleBot(token=TELEGRAM_TOKEN)
    timestamp = int(time.time())
    last_message = None
    last_error_message = None

    while True:
        try:
            response = get_api_answer(timestamp)
            homeworks = check_response(response)
            timestamp = int(response.get('current_date') or time.time())
            if not homeworks:
                logger.debug(
                    'В ответе API нет новых статусов домашней работы.'
                )
            else:
                message = parse_status(homeworks[0])
                if message != last_message:
                    send_message(bot, message)
                    last_message = message
            last_error_message = None
        except Exception as error:
            message = f'Сбой в работе программы: {error}'
            logger.error(message, exc_info=True)
            if message != last_error_message:
                send_message(bot, message)
                last_error_message = message
        time.sleep(RETRY_PERIOD)


if __name__ == '__main__':
    main()
