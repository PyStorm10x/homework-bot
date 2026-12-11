"""Источники данных Bot Watchdog."""

import logging

from exceptions import SourceDataError
from sources.base import DataSource, Event
from sources.currency import CurrencySource
from sources.practicum import PracticumSource
from sources.weather import WeatherSource

logger = logging.getLogger(__name__)

SOURCE_TYPES = {
    'homework': PracticumSource,
    'currency': CurrencySource,
    'weather': WeatherSource,
}

__all__ = [
    'CurrencySource',
    'DataSource',
    'Event',
    'PracticumSource',
    'SOURCE_TYPES',
    'WeatherSource',
    'build_source',
    'enabled_source_types',
]


def build_source(source_type, params=None):
    """Создаёт источник указанного типа с параметрами подписки."""
    factory = SOURCE_TYPES.get(source_type)
    if factory is None:
        raise SourceDataError(
            'Неизвестный тип источника: {0!r}.'.format(source_type)
        )
    return factory(**(params or {}))


def enabled_source_types(config):
    """Возвращает типы источников, доступные при данной конфигурации."""
    types = ['currency', 'weather']
    if config.has_practicum:
        types.append('homework')
    else:
        logger.info(
            'Токен Практикума не задан — источник homework отключён.'
        )
    return types
