"""Хранилище состояния Bot Watchdog на SQLite.

Хранит подписки пользователей и состояние дедупликации, чтобы оно
переживало перезапуск процесса. Доступ к соединению защищён
threading.Lock, включён режим WAL для конкурентного чтения.
"""

import json
import logging
import os
import sqlite3
import threading
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

SCHEMA = (
    '''
    CREATE TABLE IF NOT EXISTS subscriptions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id INTEGER NOT NULL,
        source_type TEXT NOT NULL,
        params TEXT NOT NULL,
        created_at TEXT NOT NULL,
        active INTEGER NOT NULL DEFAULT 1,
        last_state TEXT,
        last_notified_at TEXT
    )
    ''',
    '''
    CREATE TABLE IF NOT EXISTS last_sent (
        chat_id INTEGER NOT NULL,
        event_key TEXT NOT NULL,
        sent_at TEXT NOT NULL,
        PRIMARY KEY (chat_id, event_key)
    )
    ''',
)


def utc_iso():
    """Возвращает текущее время в UTC в формате ISO 8601."""
    return datetime.now(timezone.utc).isoformat()


class Storage:
    """Потокобезопасное хранилище подписок и состояния."""

    def __init__(self, db_path):
        """Открывает базу и создаёт схему при необходимости."""
        self.db_path = db_path
        directory = os.path.dirname(db_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self):
        with self._lock:
            self._conn.execute('PRAGMA journal_mode=WAL;')
            for statement in SCHEMA:
                self._conn.execute(statement)
            self._conn.commit()

    def add_subscription(self, chat_id, source_type, params):
        """Добавляет активную подписку и возвращает её номер."""
        with self._lock:
            cursor = self._conn.execute(
                'INSERT INTO subscriptions '
                '(chat_id, source_type, params, created_at) '
                'VALUES (?, ?, ?, ?)',
                (
                    chat_id,
                    source_type,
                    json.dumps(params, ensure_ascii=False),
                    utc_iso(),
                ),
            )
            self._conn.commit()
            return cursor.lastrowid

    def list_subscriptions(self, chat_id):
        """Возвращает активные подписки пользователя."""
        with self._lock:
            rows = self._conn.execute(
                'SELECT * FROM subscriptions '
                'WHERE chat_id = ? AND active = 1 ORDER BY id',
                (chat_id,),
            ).fetchall()
        return [self._row_to_dict(row) for row in rows]

    def active_subscriptions(self):
        """Возвращает все активные подписки всех пользователей."""
        with self._lock:
            rows = self._conn.execute(
                'SELECT * FROM subscriptions WHERE active = 1 ORDER BY id'
            ).fetchall()
        return [self._row_to_dict(row) for row in rows]

    def deactivate_subscription(self, chat_id, sub_id):
        """Отключает подписку. Возвращает True, если что-то изменено."""
        with self._lock:
            cursor = self._conn.execute(
                'UPDATE subscriptions SET active = 0 '
                'WHERE id = ? AND chat_id = ? AND active = 1',
                (sub_id, chat_id),
            )
            self._conn.commit()
            return cursor.rowcount > 0

    def update_subscription_state(self, sub_id, last_state, last_notified_at):
        """Обновляет состояние edge-trigger для подписки."""
        with self._lock:
            self._conn.execute(
                'UPDATE subscriptions SET last_state = ?, '
                'last_notified_at = ? WHERE id = ?',
                (last_state, last_notified_at, sub_id),
            )
            self._conn.commit()

    def has_sent(self, chat_id, event_key):
        """Проверяет, отправлялось ли событие этому пользователю."""
        with self._lock:
            row = self._conn.execute(
                'SELECT 1 FROM last_sent WHERE chat_id = ? AND event_key = ?',
                (chat_id, event_key),
            ).fetchone()
        return row is not None

    def mark_sent(self, chat_id, event_key):
        """Отмечает событие как отправленное пользователю."""
        with self._lock:
            self._conn.execute(
                'INSERT OR REPLACE INTO last_sent '
                '(chat_id, event_key, sent_at) VALUES (?, ?, ?)',
                (chat_id, event_key, utc_iso()),
            )
            self._conn.commit()

    def close(self):
        """Закрывает соединение с базой."""
        with self._lock:
            self._conn.close()

    @staticmethod
    def _row_to_dict(row):
        """Преобразует строку БД в словарь с разобранными параметрами."""
        result = dict(row)
        result['params'] = json.loads(result['params'])
        return result
