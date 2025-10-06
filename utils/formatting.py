from datetime import datetime
import config
from utils.weight_calculator import format_weight_display
from database import models as db_models


def format_user_profile(user, base_exercises):
    """Форматирование профиля пользователя"""
    text = f"""👤 <b>Ваш профиль</b>

📝 Имя: {user['name']}
📊 Уровень: {user['level'].capitalize()}
🎯 Цель: {user['goal'].capitalize()}
🏋️ Режим: {user['training_mode'].capitalize()}

💪 <b>Базовые упражнения:</b>
"""
    for ex in base_exercises:
        text += f"\n• {ex['muscle_group'].capitalize()}: {ex['name']} ({ex['max_weight']} кг)"

    return text


def format_exercise_details(exercise, sets, rest_time):
    """Форматирование деталей упражнения"""
    text = f"<b>{exercise['name']}</b>\n\n"

    for i, s in enumerate(sets, 1):
        weight_str = format_weight_display(s['weight'], s.get('equipment_type', 'штанга'))
        text += f"Подход {i}: {weight_str} × {s['target_reps']} повторений\n"

    text += f"\n⏱ Рекомендуемый отдых: {rest_time}"

    return text


def format_workout_stats(exercises):
    """Форматирование статистики тренировки"""
    total = len(set([e['exercise_id'] for e in exercises]))
    completed = len(set([e['exercise_id'] for e in exercises if e.get('actual_reps') is not None]))

    # Считаем частично выполненные
    partially = 0
    skipped = 0

    ex_groups = {}
    for e in exercises:
        if e['exercise_id'] not in ex_groups:
            ex_groups[e['exercise_id']] = []
        ex_groups[e['exercise_id']].append(e)

    for ex_id, sets in ex_groups.items():
        has_actual = any(s.get('actual_reps') is not None for s in sets)
        all_actual = all(s.get('actual_reps') is not None for s in sets)

        if not has_actual:
            skipped += 1
        elif not all_actual:
            partially += 1

    fully_completed = completed - partially

    # Считаем тоннаж
    tonnage = calculate_tonnage(exercises)

    # Считаем длительность
    duration = calculate_duration(exercises)

    text = f"""🎉 <b>Тренировка завершена!</b> 💪

📊 <b>Статистика:</b>
✅ Выполнено: {fully_completed} из {total} упражнений"""

    if partially > 0:
        text += f"\n⚠️ Частично: {partially} упражнений"
    if skipped > 0:
        text += f"\n❌ Пропущено: {skipped} упражнений"

    if tonnage > 0:
        text += f"\n\n🏋️ Общий тоннаж: {tonnage} кг"
    if duration:
        text += f"\n⏱️ Длительность: {duration}"

    return text


def calculate_tonnage(exercises):
    """Расчет общего тоннажа"""
    tonnage = 0
    for ex in exercises:
        if ex.get('actual_reps') and ex['weight'] > 0:
            tonnage += ex['weight'] * ex['actual_reps']
    return tonnage


def calculate_duration(exercises):
    """Расчет длительности тренировки"""
    if not exercises:
        return None

    times = [datetime.fromisoformat(e['created_at']) for e in exercises if e.get('created_at')]
    if len(times) < 2:
        return None

    duration_minutes = int((max(times) - min(times)).total_seconds() / 60)

    if duration_minutes < 60:
        return f"{duration_minutes} минут"
    else:
        hours = duration_minutes // 60
        minutes = duration_minutes % 60
        return f"{hours} ч {minutes} мин"


def format_workout_history_detail(workout, exercises):
    """Форматирование деталей тренировки из истории"""
    date_str = datetime.strptime(workout['date'], '%Y-%m-%d').strftime('%d.%m.%Y')

    text = f"📅 <b>Тренировка от {date_str}</b>\n"
    text += f"🏋️ Режим: {workout['training_mode'].capitalize()}\n\n"

    # Группируем упражнения
    ex_groups = {}
    for e in exercises:
        if e['exercise_id'] not in ex_groups:
            ex_groups[e['exercise_id']] = {
                'name': e['name'],
                'sets': []
            }
        ex_groups[e['exercise_id']]['sets'].append(e)

    for ex_id, data in ex_groups.items():
        text += f"<b>{data['name']}</b>\n"
        for s in data['sets']:
            actual = s.get('actual_reps', '—')
            text += f"  {s['weight']} кг × {actual}/{s['target_reps']}\n"
        text += "\n"

    # Статистика
    tonnage = calculate_tonnage(exercises)
    duration = calculate_duration(exercises)

    if tonnage > 0:
        text += f"🏋️ Тоннаж: {tonnage} кг\n"
    if duration:
        text += f"⏱️ Длительность: {duration}\n"

    return text


def format_date(date_str):
    """Форматирование даты в DD.MM.YYYY"""
    try:
        date_obj = datetime.strptime(date_str, '%Y-%m-%d')
        return date_obj.strftime('%d.%m.%Y')
    except:
        return date_str