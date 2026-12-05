"""Модуль инициализации основной и изолированной тестовой баз данных SQLite."""

from pathlib import Path
import sqlite3

MAIN_DB_PATH = "coworking_main.db"
TEST_DB_PATH = "coworking_test.db"


def get_connection(db_path: str = MAIN_DB_PATH) -> sqlite3.Connection:
    """Открывает соединение с SQLite и включает контроль внешних ключей."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_database(db_path: str = MAIN_DB_PATH, seed_data: bool = True) -> None:
    """Создаёт 3 таблицы (users, resources, bookings) и заполняет стартовые ресурсы."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                login TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                full_name TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS resources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                type TEXT NOT NULL,
                capacity INTEGER NOT NULL CHECK (capacity > 0),
                equipment TEXT NOT NULL DEFAULT '',
                is_active INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                resource_id INTEGER NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                CHECK (end_time > start_time),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (resource_id) REFERENCES resources(id) ON DELETE CASCADE
            );
            """
        )

        if seed_data:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM resources;").fetchone()
            if row["cnt"] == 0:
                default_resources = [
                    ("Рабочее место №1 (Open-Space)", "Рабочее место", 1, "Монитор 27\", розетка, Wi-Fi", 1),
                    ("Рабочее место №2 (У окна)", "Рабочее место", 1, "Монитор 24\", настольная лампа", 1),
                    ("Скайп-кабина №1", "Скайп-кабина", 1, "Звукоизоляция, кольцевой свет, Wi-Fi", 1),
                    ("Переговорная «Альфа»", "Переговорная", 6, "Маркерная доска, TV-панель, HDMI", 1),
                    ("Конференц-зал «Бета»", "Переговорная", 12, "Проектор, флипчарт, видеосвязь", 1),
                ]
                conn.executemany(
                    """
                    INSERT INTO resources (name, type, capacity, equipment, is_active)
                    VALUES (?, ?, ?, ?, ?);
                    """,
                    default_resources,
                )
        conn.commit()


def drop_database(db_path: str = TEST_DB_PATH) -> None:
    """Удаляет файл тестовой базы данных после завершения прогона тестов."""
    db_file = Path(db_path)
    if db_file.exists():
        db_file.unlink()
