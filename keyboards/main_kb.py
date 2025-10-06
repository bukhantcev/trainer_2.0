from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
import config


# ============== REPLY КЛАВИАТУРЫ ==============

def main_menu_kb(is_admin=False):
    """Главное меню"""
    kb = [
        [KeyboardButton(text="👤 Личный кабинет"), KeyboardButton(text="💪 Тренировки")]
    ]
    if is_admin:
        kb.append([KeyboardButton(text="👨‍💼 Админ")])
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)


# ============== INLINE КЛАВИАТУРЫ ==============

# Анкета
def level_kb():
    """Выбор уровня подготовки"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Новичок", callback_data="level:новичок")],
        [InlineKeyboardButton(text="Средний", callback_data="level:средний")],
        [InlineKeyboardButton(text="Продвинутый", callback_data="level:продвинутый")]
    ])


def training_mode_kb():
    """Выбор режима тренировок"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Сплит (3 раза в неделю)", callback_data="mode:сплит")],
        [InlineKeyboardButton(text="Фулбади (2 раза в неделю)", callback_data="mode:фулбади")]
    ])


def goal_kb():
    """Выбор цели тренировок"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Сила", callback_data="goal:сила")],
        [InlineKeyboardButton(text="Масса", callback_data="goal:масса")],
        [InlineKeyboardButton(text="Похудение", callback_data="goal:похудение")]
    ])


def exercises_kb(exercises, callback_prefix="exercise"):
    """Список упражнений на выбор"""
    buttons = []
    for ex in exercises:
        buttons.append([InlineKeyboardButton(
            text=ex['name'],
            callback_data=f"{callback_prefix}:{ex['id']}"
        )])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# Личный кабинет
def profile_kb():
    """Меню личного кабинета"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Мой профиль", callback_data="profile:view")],
        [InlineKeyboardButton(text="✏️ Изменить имя", callback_data="profile:edit_name")],
        [InlineKeyboardButton(text="📊 Изменить уровень", callback_data="profile:edit_level")],
        [InlineKeyboardButton(text="🎯 Изменить цель", callback_data="profile:edit_goal")],
        [InlineKeyboardButton(text="🏋️ Изменить режим", callback_data="profile:edit_mode")],
        [InlineKeyboardButton(text="💪 Изменить базовые упражнения", callback_data="profile:edit_exercises")],
        [InlineKeyboardButton(text="🗑️ Удалить аккаунт", callback_data="profile:delete")],
    ])


def muscle_groups_kb():
    """Выбор группы мышц для изменения базового упражнения"""
    buttons = []
    for group in config.MUSCLE_GROUPS[:-1]:  # Без пресса
        buttons.append([InlineKeyboardButton(text=group.capitalize(), callback_data=f"mg:{group}")])
    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="profile:menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def confirm_kb(action):
    """Подтверждение действия"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Да", callback_data=f"confirm:{action}")],
        [InlineKeyboardButton(text="❌ Нет", callback_data=f"cancel:{action}")]
    ])


# Тренировки
def workouts_menu_kb():
    """Меню тренировок"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Новая тренировка", callback_data="workout:new")],
        [InlineKeyboardButton(text="📊 История тренировок", callback_data="workout:history")],
        [InlineKeyboardButton(text="🗑️ Удалить все тренировки", callback_data="workout:delete_all")],
    ])


def split_pairs_kb():
    """Выбор пары групп мышц для сплита"""
    buttons = []
    for i, (main, secondary) in enumerate(config.SPLIT_PAIRS):
        text = f"💪 {main.capitalize()} + {secondary.capitalize()}"
        buttons.append([InlineKeyboardButton(text=text, callback_data=f"split:{i}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def workout_exercises_kb(exercises, workout_id):
    """Список упражнений тренировки"""
    buttons = []

    # Группируем упражнения по exercise_id
    unique_exercises = {}
    for ex in exercises:
        if ex['exercise_id'] not in unique_exercises:
            unique_exercises[ex['exercise_id']] = ex

    for ex in unique_exercises.values():
        # Определяем статус
        status = get_exercise_status(exercises, ex['exercise_id'])
        buttons.append([InlineKeyboardButton(
            text=f"{status} {ex['name']}",
            callback_data=f"wex:{workout_id}:{ex['exercise_id']}"
        )])

    buttons.append([InlineKeyboardButton(text="🏁 Завершить тренировку", callback_data=f"workout:finish:{workout_id}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def exercise_actions_kb(workout_id, exercise_id, has_video_or_desc=False):
    """Действия с упражнением"""
    buttons = [
        [InlineKeyboardButton(text="✅ Выполнено", callback_data=f"wex_done:{workout_id}:{exercise_id}")],
        [InlineKeyboardButton(text="❌ Не выполнено", callback_data=f"wex_skip:{workout_id}:{exercise_id}")],
    ]
    if has_video_or_desc:
        buttons.append(
            [InlineKeyboardButton(text="📹 Посмотреть технику", callback_data=f"wex_tech:{workout_id}:{exercise_id}")])
    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data=f"workout:view:{workout_id}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def workout_history_kb(workouts):
    """История тренировок"""
    buttons = []
    for w in workouts:
        date_str = datetime.strptime(w['date'], '%Y-%m-%d').strftime('%d.%m.%Y')
        # Подсчитываем упражнения
        ex_count = len(set([ex['exercise_id'] for ex in models.get_workout_exercises(w['id'])]))
        status = "✅" if all(ex.get('actual_reps') is not None for ex in models.get_workout_exercises(w['id'])) else "⏳"

        buttons.append([InlineKeyboardButton(
            text=f"📅 {date_str} — {ex_count} упр. — {status}",
            callback_data=f"wh:{w['id']}"
        )])

    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="workout:menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def workout_detail_kb(workout_id):
    """Детали тренировки"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🗑️ Удалить тренировку", callback_data=f"workout:delete:{workout_id}")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="workout:history")]
    ])


# Админ меню
def admin_menu_kb():
    """Клавиатура админ-меню"""
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Упражнения", callback_data="admin:exercises")],
        [InlineKeyboardButton(text="➕ Добавить упражнение", callback_data="admin:add_exercise")],
        [InlineKeyboardButton(text="📥 Обновить из файла", callback_data="admin:import")],
        [InlineKeyboardButton(text="📤 Экспортировать справочник", callback_data="admin:export")],
    ])


def admin_muscle_group_kb():
    """Выбор группы мышц (админ)"""
    buttons = []
    for group in config.MUSCLE_GROUPS:
        buttons.append([InlineKeyboardButton(text=group.capitalize(), callback_data=f"admin_mg:{group}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def admin_exercise_type_kb():
    """Выбор типа упражнения (админ)"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Базовое", callback_data="admin_type:base")],
        [InlineKeyboardButton(text="Изолирующее", callback_data="admin_type:iso")]
    ])


def skip_kb(callback_data):
    """Кнопка пропустить"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Пропустить", callback_data=callback_data)]
    ])


# Утилиты
def get_exercise_status(exercises, exercise_id):
    """Получить статус выполнения упражнения"""
    ex_sets = [e for e in exercises if e['exercise_id'] == exercise_id]

    if not ex_sets:
        return "⏳"

    # Проверяем все подходы
    all_done = all(s.get('actual_reps') is not None for s in ex_sets)
    if not all_done:
        return "⏳"

    # Проверяем выполнение целевых повторений
    all_target = all(s.get('actual_reps', 0) >= s['target_reps'] for s in ex_sets)
    if all_target:
        return "✅"

    # Проверяем провал (меньше минимума)
    any_failed = any(s.get('actual_reps', 0) < s['target_reps'] * 0.7 for s in ex_sets)
    if any_failed:
        return "❌"

    return "⚠️"


# Импорты для использования в функциях
from datetime import datetime
from database import models