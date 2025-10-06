import sqlite3
import config
from datetime import datetime


def init_db():
    """Инициализация базы данных и создание таблиц"""
    conn = sqlite3.connect(config.DATABASE_PATH)
    cursor = conn.cursor()

    # Включаем поддержку внешних ключей
    cursor.execute("PRAGMA foreign_keys = ON")

    # Таблица пользователей
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tg_id INTEGER UNIQUE NOT NULL,
        name TEXT,
        level TEXT,
        training_mode TEXT,
        goal TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Таблица справочника упражнений
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS exercises_library (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        muscle_group TEXT NOT NULL,
        is_base BOOLEAN NOT NULL,
        weight_coefficient REAL,
        equipment_type TEXT DEFAULT 'штанга',
        description TEXT,
        video_file_id TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Таблица выбранных базовых упражнений пользователя
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS user_base_exercises (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        exercise_id INTEGER NOT NULL,
        max_weight INTEGER,
        muscle_group TEXT,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY (exercise_id) REFERENCES exercises_library(id),
        UNIQUE(user_id, muscle_group)
    )
    """)

    # Таблица тренировок
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS workouts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        date DATE NOT NULL,
        training_mode TEXT,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)

    # Таблица упражнений в тренировке
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS workout_exercises (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        workout_id INTEGER NOT NULL,
        exercise_id INTEGER NOT NULL,
        set_number INTEGER NOT NULL,
        weight INTEGER,
        target_reps INTEGER,
        actual_reps INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (workout_id) REFERENCES workouts(id) ON DELETE CASCADE,
        FOREIGN KEY (exercise_id) REFERENCES exercises_library(id)
    )
    """)

    # Создаем индексы для ускорения запросов
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_tg_id ON users(tg_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_workouts_user_id ON workouts(user_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_workouts_date ON workouts(date)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_workout_exercises_workout_id ON workout_exercises(workout_id)")

    # Миграция: добавляем поле equipment_type если его нет
    try:
        cursor.execute("ALTER TABLE exercises_library ADD COLUMN equipment_type TEXT DEFAULT 'штанга'")
        print(f"[{datetime.now().strftime('%d.%m.%Y %H:%M:%S')}] Добавлено поле equipment_type")
    except sqlite3.OperationalError:
        # Поле уже существует
        pass

    conn.commit()
    conn.close()

    print(f"[{datetime.now().strftime('%d.%m.%Y %H:%M:%S')}] База данных инициализирована")


def get_connection():
    """Получить соединение с базой данных"""
    conn = sqlite3.connect(config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn