from database.db import get_connection
from datetime import datetime

# ============== USERS ==============

def get_user_by_tg_id(tg_id):
    """Получить пользователя по tg_id"""
    conn = get_connection()
    user = conn.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,)).fetchone()
    conn.close()
    return dict(user) if user else None

def create_user(tg_id, name, level, training_mode, goal):
    """Создать нового пользователя"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO users (tg_id, name, level, training_mode, goal)
        VALUES (?, ?, ?, ?, ?)
    """, (tg_id, name, level, training_mode, goal))
    user_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return user_id

def update_user(tg_id, **kwargs):
    """Обновить данные пользователя"""
    conn = get_connection()
    updates = ", ".join([f"{k} = ?" for k in kwargs.keys()])
    values = list(kwargs.values()) + [tg_id]
    conn.execute(f"UPDATE users SET {updates} WHERE tg_id = ?", values)
    conn.commit()
    conn.close()

def delete_user(tg_id):
    """Удалить пользователя"""
    conn = get_connection()
    conn.execute("DELETE FROM users WHERE tg_id = ?", (tg_id,))
    conn.commit()
    conn.close()

# ============== EXERCISES LIBRARY ==============

def get_exercises_by_group(muscle_group, is_base=None):
    """Получить упражнения по группе мышц"""
    conn = get_connection()
    if is_base is not None:
        exercises = conn.execute(
            "SELECT * FROM exercises_library WHERE muscle_group = ? AND is_base = ?",
            (muscle_group, is_base)
        ).fetchall()
    else:
        exercises = conn.execute(
            "SELECT * FROM exercises_library WHERE muscle_group = ?",
            (muscle_group,)
        ).fetchall()
    conn.close()
    return [dict(ex) for ex in exercises]

def get_exercise_by_id(exercise_id):
    """Получить упражнение по ID"""
    conn = get_connection()
    exercise = conn.execute("SELECT * FROM exercises_library WHERE id = ?", (exercise_id,)).fetchone()
    conn.close()
    return dict(exercise) if exercise else None

def get_exercise_by_name(name):
    """Получить упражнение по названию"""
    conn = get_connection()
    exercise = conn.execute(
        "SELECT * FROM exercises_library WHERE LOWER(TRIM(name)) = LOWER(TRIM(?))",
        (name,)
    ).fetchone()
    conn.close()
    return dict(exercise) if exercise else None

def add_exercise(name, muscle_group, is_base, weight_coefficient, equipment_type='штанга', description=None, video_file_id=None):
    """Добавить упражнение в справочник"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO exercises_library (name, muscle_group, is_base, weight_coefficient, equipment_type, description, video_file_id)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (name, muscle_group, is_base, weight_coefficient, equipment_type, description, video_file_id))
    exercise_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return exercise_id

def update_exercise(exercise_id, **kwargs):
    """Обновить упражнение по ID"""
    conn = get_connection()
    updates = ", ".join([f"{k} = ?" for k in kwargs.keys()])
    values = list(kwargs.values()) + [exercise_id]
    conn.execute(f"UPDATE exercises_library SET {updates} WHERE id = ?", values)
    conn.commit()
    conn.close()

def update_exercise_by_name(name, **kwargs):
    """Обновить упражнение по названию (для импорта из Excel)"""
    conn = get_connection()
    # Сначала находим ID по названию
    exercise = get_exercise_by_name(name)
    if exercise:
        update_exercise(exercise['id'], **kwargs)

def delete_exercise(exercise_id):
    """Удалить упражнение по ID"""
    conn = get_connection()
    conn.execute("DELETE FROM exercises_library WHERE id = ?", (exercise_id,))
    conn.commit()
    conn.close()

def delete_exercise_by_name(name):
    """Удалить упражнение по названию"""
    conn = get_connection()
    conn.execute("DELETE FROM exercises_library WHERE LOWER(TRIM(name)) = LOWER(TRIM(?))", (name,))
    conn.commit()
    conn.close()

def get_all_exercises():
    """Получить все упражнения"""
    conn = get_connection()
    exercises = conn.execute("SELECT * FROM exercises_library ORDER BY muscle_group, is_base DESC, name").fetchall()
    conn.close()
    return [dict(ex) for ex in exercises]

# ============== USER BASE EXERCISES ==============

def add_user_base_exercise(user_id, exercise_id, max_weight, muscle_group):
    """Добавить базовое упражнение пользователя"""
    conn = get_connection()
    conn.execute("""
        INSERT OR REPLACE INTO user_base_exercises (user_id, exercise_id, max_weight, muscle_group)
        VALUES (?, ?, ?, ?)
    """, (user_id, exercise_id, max_weight, muscle_group))
    conn.commit()
    conn.close()

def get_user_base_exercises(user_id):
    """Получить все базовые упражнения пользователя"""
    conn = get_connection()
    exercises = conn.execute("""
        SELECT ube.*, el.name, el.muscle_group
        FROM user_base_exercises ube
        JOIN exercises_library el ON ube.exercise_id = el.id
        WHERE ube.user_id = ?
    """, (user_id,)).fetchall()
    conn.close()
    return [dict(ex) for ex in exercises]

def get_user_base_exercise_by_group(user_id, muscle_group):
    """Получить базовое упражнение пользователя для группы мышц"""
    conn = get_connection()
    exercise = conn.execute("""
        SELECT ube.*, el.name, el.weight_coefficient
        FROM user_base_exercises ube
        JOIN exercises_library el ON ube.exercise_id = el.id
        WHERE ube.user_id = ? AND ube.muscle_group = ?
    """, (user_id, muscle_group)).fetchone()
    conn.close()
    return dict(exercise) if exercise else None

def get_users_with_base_exercise(exercise_id):
    """Получить всех пользователей с данным базовым упражнением"""
    conn = get_connection()
    users = conn.execute("""
        SELECT u.tg_id, u.name, ube.muscle_group
        FROM user_base_exercises ube
        JOIN users u ON ube.user_id = u.id
        WHERE ube.exercise_id = ?
    """, (exercise_id,)).fetchall()
    conn.close()
    return [dict(u) for u in users]

# ============== WORKOUTS ==============

def create_workout(user_id, training_mode, date=None):
    """Создать новую тренировку"""
    conn = get_connection()
    cursor = conn.cursor()
    if date is None:
        date = datetime.now().strftime('%Y-%m-%d')
    cursor.execute("""
        INSERT INTO workouts (user_id, date, training_mode)
        VALUES (?, ?, ?)
    """, (user_id, date, training_mode))
    workout_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return workout_id

def get_user_workouts(user_id, limit=10):
    """Получить последние тренировки пользователя"""
    conn = get_connection()
    workouts = conn.execute("""
        SELECT * FROM workouts
        WHERE user_id = ?
        ORDER BY date DESC, created_at DESC
        LIMIT ?
    """, (user_id, limit)).fetchall()
    conn.close()
    return [dict(w) for w in workouts]

def get_workout_by_id(workout_id):
    """Получить тренировку по ID"""
    conn = get_connection()
    workout = conn.execute("SELECT * FROM workouts WHERE id = ?", (workout_id,)).fetchone()
    conn.close()
    return dict(workout) if workout else None

def get_last_workout(user_id):
    """Получить последнюю тренировку пользователя"""
    conn = get_connection()
    workout = conn.execute("""
        SELECT * FROM workouts
        WHERE user_id = ?
        ORDER BY date DESC, created_at DESC
        LIMIT 1
    """, (user_id,)).fetchone()
    conn.close()
    return dict(workout) if workout else None

def delete_workout(workout_id):
    """Удалить тренировку"""
    conn = get_connection()
    conn.execute("DELETE FROM workouts WHERE id = ?", (workout_id,))
    conn.commit()
    conn.close()

def delete_all_user_workouts(user_id):
    """Удалить все тренировки пользователя"""
    conn = get_connection()
    conn.execute("DELETE FROM workouts WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

# ============== WORKOUT EXERCISES ==============

def add_workout_exercise(workout_id, exercise_id, set_number, weight, target_reps):
    """Добавить упражнение в тренировку"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO workout_exercises (workout_id, exercise_id, set_number, weight, target_reps)
        VALUES (?, ?, ?, ?, ?)
    """, (workout_id, exercise_id, set_number, weight, target_reps))
    conn.commit()
    conn.close()

def get_workout_exercises(workout_id):
    """Получить все упражнения тренировки"""
    conn = get_connection()
    exercises = conn.execute("""
        SELECT we.*, el.name, el.muscle_group, el.equipment_type
        FROM workout_exercises we
        JOIN exercises_library el ON we.exercise_id = el.id
        WHERE we.workout_id = ?
        ORDER BY we.id, we.set_number
    """, (workout_id,)).fetchall()
    conn.close()
    return [dict(ex) for ex in exercises]

def update_workout_exercise_reps(workout_id, exercise_id, actual_reps_list):
    """Обновить фактические повторения для упражнения"""
    conn = get_connection()
    cursor = conn.cursor()
    for set_num, reps in enumerate(actual_reps_list, start=1):
        cursor.execute("""
            UPDATE workout_exercises
            SET actual_reps = ?, created_at = CURRENT_TIMESTAMP
            WHERE workout_id = ? AND exercise_id = ? AND set_number = ?
        """, (reps, workout_id, exercise_id, set_num))
    conn.commit()
    conn.close()

def get_last_exercise_performance(user_id, exercise_id):
    """Получить последнее выполнение упражнения пользователем"""
    conn = get_connection()
    sets = conn.execute("""
        SELECT we.*, w.date, el.equipment_type
        FROM workout_exercises we
        JOIN workouts w ON we.workout_id = w.id
        JOIN exercises_library el ON we.exercise_id = el.id
        WHERE w.user_id = ? AND we.exercise_id = ?
        ORDER BY w.date DESC, w.created_at DESC, we.set_number
        LIMIT 10
    """, (user_id, exercise_id)).fetchall()
    conn.close()
    return [dict(s) for s in sets]

