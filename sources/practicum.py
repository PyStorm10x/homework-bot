"""Адаптер источника «Практикум.Домашка».

Это первый источник проекта. Адаптер переиспользует функции
homework.py, не изменяя их публичные контракты, на которые опираются
автотесты Практикума.
"""

import logging
import time

from homework import check_response, get_api_answer, parse_status
from sources.base import DataSource, Event

logger = logging.getLogger(__name__)

SOURCE_TYPE = 'homework'


class PracticumSource(DataSource):
    """Источник статусов домашних работ Практикума."""

    name = 'practicum'
    source_type = SOURCE_TYPE
    mode = 'stream'

    def __init__(self, from_date=None, **kwargs):
        """Создаёт источник с точкой отсчёта изменений."""
        self._cursor = (
            int(from_date) if from_date is not None else int(time.time())
        )

    def fetch(self):
        """Возвращает события по изменившимся статусам домашних работ."""
        response = get_api_answer(self._cursor)
        homeworks = check_response(response)
        current_date = response.get('current_date')
        if current_date:
            self._cursor = int(current_date)
        events = []
        for homework in homeworks:
            event = self._to_event(homework)
            if event is not None:
                events.append(event)
        return events

    def _to_event(self, homework):
        """Преобразует одну домашку в событие или None при ошибке."""
        try:
            text = parse_status(homework)
        except Exception as error:
            logger.error(
                'Не удалось разобрать домашнюю работу %r: %s',
                homework.get('homework_name'),
                error,
            )
            return None
        key = '{0}:{1}'.format(
            homework.get('homework_name'),
            homework.get('status'),
        )
        return Event(source=self.name, key=key, text=text)
