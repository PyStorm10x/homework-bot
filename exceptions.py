
"""Собственные исключения бота-ассистента."""


class HomeworkBotError(Exception):
    """Базовое исключение проекта."""


class EndpointNotFoundError(HomeworkBotError):
    """Эндпоинт API недоступен или вернул код, отличный от 200."""


class APIResponseError(HomeworkBotError):
    """Сбой при выполнении запроса к API или некорректный ответ API."""


class UnexpectedStatusError(HomeworkBotError):
    """В ответе API недокументированный статус домашней работы."""


class MissingKeyError(HomeworkBotError, KeyError):
    """В ответе API отсутствует ожидаемый ключ."""


class APITypeError(HomeworkBotError, TypeError):
    """Структура данных в ответе API не соответствует документации."""


class JSONDecodeError(APIResponseError):
    """Ответ API не удалось декодировать как JSON."""


class SourceError(HomeworkBotError):
    """Базовая ошибка при работе источника данных."""


class SourceDataError(SourceError):
    """Данные источника не соответствуют ожидаемой структуре."""
