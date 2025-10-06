import config
from database import models
from utils.weight_calculator import adjust_weight_for_equipment


def get_recommended_split_pair(user_id):
    """Получить рекомендуемую пару для следующей тренировки"""

    last_workout = models.get_last_workout(user_id)

    if not last_workout or last_workout['training_mode'] != 'сплит':
        # Первая тренировка или была fullbody - рекомендуем первую пару
        return 0, config.SPLIT_PAIRS[0]

    # Определяем какая пара была в последней тренировке
    last_exercises = models.get_workout_exercises(last_workout['id'])

    if not last_exercises:
        return 0, config.SPLIT_PAIRS[0]

    # Находим группу мышц из упражнений
    muscle_groups = set([ex['muscle_group'] for ex in last_exercises])

    # Определяем индекс последней пары
    last_pair_index = None
    for i, (main, secondary) in enumerate(config.SPLIT_PAIRS):
        if main in muscle_groups and secondary in muscle_groups:
            last_pair_index = i
            break

    if last_pair_index is None:
        return 0, config.SPLIT_PAIRS[0]

    # Рекомендуем следующую пару по циклу
    next_index = (last_pair_index + 1) % len(config.SPLIT_PAIRS)

    return next_index, config.SPLIT_PAIRS[next_index]


def generate_split_workout(user_id, user, pair_index):
    """Генерация тренировки сплит"""

    main_group, secondary_group = config.SPLIT_PAIRS[pair_index]

    # Создаем тренировку
    workout_id = models.create_workout(user_id, 'сплит')

    # Определяем количество подходов
    weekly_sets = config.WEEKLY_SETS[user['level']]

    # Для сплита каждая группа тренируется 1 раз в неделю
    main_sets = weekly_sets  # полный объем на главную группу
    secondary_sets = weekly_sets // 2  # половина на второстепенную
    press_sets = weekly_sets // 2  # половина на пресс

    # Получаем диапазон повторений
    reps_min, reps_max = config.REPS_RANGES[user['goal']][user['level']]

    # 1. Добавляем главную группу (передаем goal)
    add_main_group_exercises(user_id, workout_id, main_group, main_sets, user['level'], reps_min, reps_max,
                             user['goal'])

    # 2. Добавляем второстепенную группу (только изоляция) (передаем goal)
    add_secondary_group_exercises(user_id, workout_id, secondary_group, secondary_sets, reps_min, reps_max,
                                  user['goal'])

    # 3. Добавляем пресс
    add_press_exercises(user_id, workout_id, press_sets, reps_min, reps_max)

    return workout_id


def add_main_group_exercises(user_id, workout_id, muscle_group, total_sets, level, reps_min, reps_max, goal):
    """Добавить упражнения главной группы"""

    # Получаем базовое упражнение пользователя
    base_ex = models.get_user_base_exercise_by_group(user_id, muscle_group)

    if not base_ex:
        return

    # Распределение подходов в зависимости от уровня
    if level == 'новичок':
        # 4 подхода = 3 базы + 1 изоляция
        base_sets = 3
        iso_exercises_count = 1
        iso_sets_per_exercise = 1
    elif level == 'средний':
        # 6 подходов = 4 базы + 2 изоляции (1 упражнение × 2 подхода)
        base_sets = 4
        iso_exercises_count = 1
        iso_sets_per_exercise = 2
    else:  # продвинутый
        # 10 подходов = 4 базы + 6 изоляции (3 упражнения × 2 подхода)
        base_sets = 4
        iso_exercises_count = 3
        iso_sets_per_exercise = 2

    # Рассчитываем стартовый вес базового упражнения с учетом цели
    # ЭТО ПРИМЕНЯЕТСЯ ТОЛЬКО ДЛЯ ПЕРВОЙ ТРЕНИРОВКИ!
    if goal == 'сила':
        base_weight_with_goal = int(base_ex['max_weight'] * 0.85)
    elif goal == 'похудение':
        base_weight_with_goal = int(base_ex['max_weight'] * 0.6)
    else:  # масса
        base_weight_with_goal = int(base_ex['max_weight'] * 0.8)

    # Получаем финальный вес (с учетом истории или стартовый)
    weight = calculate_weight_from_history(user_id, base_ex['exercise_id'], base_weight_with_goal)
    target_reps = calculate_target_reps_split(user_id, base_ex['exercise_id'], reps_min, reps_max)

    # Добавляем базовое упражнение
    for set_num in range(1, base_sets + 1):
        models.add_workout_exercise(
            workout_id, base_ex['exercise_id'], set_num, weight, target_reps
        )

    # Добавляем изолирующие упражнения
    if iso_exercises_count > 0:
        iso_exercises = get_next_isolation_exercises(user_id, muscle_group, iso_exercises_count)

        for iso_ex in iso_exercises:
            # Рассчитываем стартовый вес изоляции от базы с учетом цели
            iso_weight_initial = int(base_weight_with_goal * iso_ex['weight_coefficient'])

            # Получаем вес с учетом истории
            iso_weight = calculate_weight_from_history(user_id, iso_ex['id'], iso_weight_initial)

            target_reps = calculate_target_reps_split(user_id, iso_ex['id'], reps_min, reps_max)

            for set_num in range(1, iso_sets_per_exercise + 1):
                models.add_workout_exercise(
                    workout_id, iso_ex['id'], set_num, iso_weight, target_reps
                )


def add_secondary_group_exercises(user_id, workout_id, muscle_group, total_sets, reps_min, reps_max, goal):
    """Добавить упражнения второстепенной группы (только изоляция)"""

    # Количество упражнений в зависимости от total_sets
    if total_sets <= 2:
        exercises_count = 1
        sets_per_exercise = total_sets
    elif total_sets <= 4:
        exercises_count = 2
        sets_per_exercise = total_sets // 2
    else:
        exercises_count = 2
        sets_per_exercise = 3

    # Получаем изолирующие упражнения
    iso_exercises = get_next_isolation_exercises(user_id, muscle_group, exercises_count)

    # Получаем базовое упражнение этой группы для расчета весов
    base_ex = models.get_user_base_exercise_by_group(user_id, muscle_group)

    for iso_ex in iso_exercises:
        # Рассчитываем стартовый вес с учетом цели
        if base_ex:
            # Сначала применяем коэффициент цели к базовому весу
            if goal == 'сила':
                base_weight_with_goal = int(base_ex['max_weight'] * 0.85)
            elif goal == 'похудение':
                base_weight_with_goal = int(base_ex['max_weight'] * 0.6)
            else:  # масса
                base_weight_with_goal = int(base_ex['max_weight'] * 0.8)

            # Потом применяем коэффициент упражнения
            iso_weight_initial = int(base_weight_with_goal * iso_ex['weight_coefficient'])
        else:
            iso_weight_initial = 10  # дефолтный вес если нет базового

        # Получаем вес с учетом истории
        weight = calculate_weight_from_history(user_id, iso_ex['id'], iso_weight_initial)
        target_reps = calculate_target_reps_split(user_id, iso_ex['id'], reps_min, reps_max)

        for set_num in range(1, sets_per_exercise + 1):
            models.add_workout_exercise(
                workout_id, iso_ex['id'], set_num, weight, target_reps
            )


def add_press_exercises(user_id, workout_id, total_sets, reps_min, reps_max):
    """Добавить упражнения на пресс"""

    # Количество упражнений
    if total_sets <= 2:
        exercises_count = 1
        sets_per_exercise = total_sets
    else:
        exercises_count = 2
        sets_per_exercise = total_sets // 2

    # Получаем упражнения на пресс
    press_exercises = get_next_press_exercises(user_id, exercises_count)

    for press_ex in press_exercises:
        # Пресс обычно без веса
        weight = 0
        target_reps = reps_max  # Верхняя граница для пресса

        for set_num in range(1, sets_per_exercise + 1):
            models.add_workout_exercise(
                workout_id, press_ex['id'], set_num, weight, target_reps
            )


def get_next_isolation_exercises(user_id, muscle_group, count):
    """Получить следующие изолирующие упражнения (ротация)"""

    # Получаем все изолирующие упражнения для группы
    iso_exercises = models.get_exercises_by_group(muscle_group, is_base=False)

    if not iso_exercises or len(iso_exercises) == 0:
        return []

    # Получаем последнюю тренировку с этой группой мышц
    last_workout = get_last_workout_with_muscle_group(user_id, muscle_group)

    if not last_workout:
        # Первая тренировка - берем первые упражнения
        return iso_exercises[:count]

    # Получаем упражнения из последней тренировки
    last_exercises = models.get_workout_exercises(last_workout['id'])

    # Находим последние изолирующие упражнения этой группы
    last_iso_ids = set()
    for ex in last_exercises:
        if ex['muscle_group'] == muscle_group:
            exercise = models.get_exercise_by_id(ex['exercise_id'])
            if exercise and not exercise['is_base']:
                last_iso_ids.add(ex['exercise_id'])

    if not last_iso_ids:
        # Не было изоляции - берем первые
        return iso_exercises[:count]

    # Находим индекс последнего упражнения
    last_index = -1
    for i, ex in enumerate(iso_exercises):
        if ex['id'] in last_iso_ids:
            last_index = max(last_index, i)

    # Берем следующие по циклу
    result = []
    for i in range(count):
        next_index = (last_index + 1 + i) % len(iso_exercises)
        result.append(iso_exercises[next_index])

    return result


def get_next_press_exercises(user_id, count):
    """Получить следующие упражнения на пресс (ротация)"""

    press_exercises = models.get_exercises_by_group('пресс', is_base=False)

    if not press_exercises:
        return []

    last_workout = models.get_last_workout(user_id)

    if not last_workout:
        return press_exercises[:count]

    last_exercises = models.get_workout_exercises(last_workout['id'])
    last_press_ids = set([ex['exercise_id'] for ex in last_exercises if ex['muscle_group'] == 'пресс'])

    if not last_press_ids:
        return press_exercises[:count]

    last_index = -1
    for i, ex in enumerate(press_exercises):
        if ex['id'] in last_press_ids:
            last_index = max(last_index, i)

    result = []
    for i in range(count):
        next_index = (last_index + 1 + i) % len(press_exercises)
        result.append(press_exercises[next_index])

    return result


def get_last_workout_with_muscle_group(user_id, muscle_group):
    """Получить последнюю тренировку с определенной группой мышц"""

    workouts = models.get_user_workouts(user_id, limit=20)

    for workout in workouts:
        exercises = models.get_workout_exercises(workout['id'])
        for ex in exercises:
            if ex['muscle_group'] == muscle_group:
                return workout

    return None


def calculate_weight_from_history(user_id, exercise_id, default_weight, goal=None):
    """Рассчитать вес на основе истории"""

    last_performance = models.get_last_exercise_performance(user_id, exercise_id)

    if not last_performance:
        # Первая тренировка - возвращаем default_weight без дополнительных коэффициентов
        # (коэффициенты цели уже применены в вызывающей функции)
        return default_weight

    first_set = last_performance[0]

    if first_set.get('actual_reps') is None:
        return first_set['weight']

    actual = first_set['actual_reps']
    target = first_set['target_reps']
    weight = first_set['weight']

    # Логика прогрессии для сплита
    # Перевыполнение на 2+ → +10%
    if actual >= target + 2:
        return int(weight * 1.1)

    # Недовыполнение на 2+ → -5%
    if actual <= target - 2:
        return max(int(weight * 0.95), 5)

    # В пределах ±1 → оставляем вес
    return weight


def calculate_target_reps_split(user_id, exercise_id, reps_min, reps_max):
    """Рассчитать целевые повторения для сплита"""

    last_performance = models.get_last_exercise_performance(user_id, exercise_id)

    if not last_performance:
        return reps_min

    first_set = last_performance[0]

    if first_set.get('actual_reps') is None:
        return first_set['target_reps']

    actual = first_set['actual_reps']
    target = first_set['target_reps']

    # В пределах ±1 → +1 к целевым
    if abs(actual - target) <= 1 and target < reps_max:
        return min(target + 1, reps_max)

    # Сильное перевыполнение → оставляем (вес уже увеличен)
    if actual >= target + 2:
        return target

    # Недовыполнение → повтор
    return target