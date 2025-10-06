import config
from database import models
from utils.weight_calculator import adjust_weight_for_equipment
import random


def generate_fullbody_workout(user_id, user):
    """Генерация тренировки fullbody"""

    # Создаем тренировку
    workout_id = models.create_workout(user_id, 'фулбади')

    # Получаем базовые упражнения пользователя
    base_exercises = models.get_user_base_exercises(user_id)

    # Определяем количество подходов на основе уровня
    sets_count = get_sets_per_workout(user['level'])

    # Получаем диапазон повторений
    reps_min, reps_max = config.REPS_RANGES[user['goal']][user['level']]

    # Добавляем 6 базовых упражнений
    for base_ex in base_exercises:
        exercise = models.get_exercise_by_id(base_ex['exercise_id'])

        # Рассчитываем вес С УЧЕТОМ ЦЕЛИ - ПЕРЕДАЕМ user['goal']
        weight = calculate_weight(user_id, base_ex['exercise_id'], base_ex['max_weight'], user['goal'])

        # Рассчитываем целевые повторения на основе истории
        target_reps = calculate_target_reps(user_id, base_ex['exercise_id'], reps_min, reps_max)

        # Добавляем подходы
        for set_num in range(1, sets_count + 1):
            models.add_workout_exercise(
                workout_id, base_ex['exercise_id'], set_num, weight, target_reps
            )

    # Добавляем 1 упражнение на пресс (чередуем)
    press_exercise = get_next_press_exercise(user_id)
    if press_exercise:
        # Упражнения на пресс обычно без веса или с минимальным весом
        weight = 0
        target_reps = reps_max  # Для пресса берем верхнюю границу

        for set_num in range(1, sets_count + 1):
            models.add_workout_exercise(
                workout_id, press_exercise['id'], set_num, weight, target_reps
            )

    return workout_id


def get_sets_per_workout(level):
    """Получить количество подходов на тренировку"""
    weekly_sets = config.WEEKLY_SETS[level]
    # Fullbody = 2 тренировки в неделю
    return weekly_sets // 2


def calculate_weight(user_id, exercise_id, max_weight, goal):
    """Рассчитать рабочий вес для упражнения"""

    # Получаем последнее выполнение этого упражнения
    last_performance = models.get_last_exercise_performance(user_id, exercise_id)

    if not last_performance:
        # Первая тренировка - берем от максимального веса в зависимости от цели
        if goal == 'сила':
            return int(max_weight * 0.85)  # 85% для силы
        elif goal == 'похудение':
            return int(max_weight * 0.6)  # 60% для похудения
        else:  # масса
            return int(max_weight * 0.8)  # 80% для массы

    # Анализируем первый подход последней тренировки
    first_set = last_performance[0]

    if first_set.get('actual_reps') is None:
        # Упражнение не было выполнено - оставляем тот же вес
        return first_set['weight']

    actual = first_set['actual_reps']
    target = first_set['target_reps']
    weight = first_set['weight']

    # Логика прогрессии для fullbody
    # Выполнил максимум диапазона → +10% вес
    if actual >= target:
        return int(weight * 1.1)

    # Не выполнил минимум диапазона → -5% вес
    min_reps = target - 2  # примерно минимум диапазона
    if actual < min_reps:
        return max(int(weight * 0.95), 5)  # минимум 5кг

    # В середине диапазона - оставляем вес
    return weight


def calculate_target_reps(user_id, exercise_id, reps_min, reps_max):
    """Рассчитать целевые повторения"""

    # Получаем последнее выполнение
    last_performance = models.get_last_exercise_performance(user_id, exercise_id)

    if not last_performance:
        # Первая тренировка - берем минимум диапазона
        return reps_min

    first_set = last_performance[0]

    if first_set.get('actual_reps') is None:
        # Не выполнено - повторяем
        return first_set['target_reps']

    actual = first_set['actual_reps']
    target = first_set['target_reps']

    # Выполнил целевое и это не максимум диапазона → +1 повтор
    if actual >= target and target < reps_max:
        return min(target + 1, reps_max)

    # Выполнил максимум диапазона → сброс на минимум (вес уже увеличен)
    if actual >= reps_max:
        return reps_min

    # Не выполнил целевое → повтор попытки
    return target


def get_next_press_exercise(user_id):
    """Получить следующее упражнение на пресс (ротация)"""

    # Получаем все упражнения на пресс
    press_exercises = models.get_exercises_by_group('пресс', is_base=False)

    if not press_exercises:
        return None

    # Получаем последнюю тренировку пользователя
    last_workout = models.get_last_workout(user_id)

    if not last_workout:
        # Первая тренировка - берем первое упражнение
        return press_exercises[0]

    # Получаем упражнения из последней тренировки
    last_exercises = models.get_workout_exercises(last_workout['id'])

    # Находим последнее упражнение на пресс
    last_press = None
    for ex in last_exercises:
        if ex['muscle_group'] == 'пресс':
            last_press = ex['exercise_id']
            break

    if not last_press:
        # Не было пресса в последней тренировке
        return press_exercises[0]

    # Находим индекс последнего упражнения
    for i, ex in enumerate(press_exercises):
        if ex['id'] == last_press:
            # Берем следующее по циклу
            next_index = (i + 1) % len(press_exercises)
            return press_exercises[next_index]

    # Если не нашли - берем первое
    return press_exercises[0]