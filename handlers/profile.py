from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import models
from keyboards.main_kb import *
from utils.formatting import format_user_profile
import config

router = Router()


# Состояния для редактирования
class ProfileEdit(StatesGroup):
    edit_name = State()
    edit_weight = State()


@router.message(F.text == "👤 Личный кабинет")
async def profile_menu(message: Message):
    """Меню личного кабинета"""
    await message.answer(
        "👤 <b>Личный кабинет</b>\n\nВыбери действие:",
        reply_markup=profile_kb(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "profile:view")
async def show_profile(callback: CallbackQuery):
    """Показать профиль пользователя"""
    user = models.get_user_by_tg_id(callback.from_user.id)
    base_exercises = models.get_user_base_exercises(user['id'])

    text = format_user_profile(user, base_exercises)

    await callback.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="profile:menu")]
        ]),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "profile:menu")
async def back_to_profile_menu(callback: CallbackQuery):
    """Вернуться в меню профиля"""
    await callback.message.edit_text(
        "👤 <b>Личный кабинет</b>\n\nВыбери действие:",
        reply_markup=profile_kb(),
        parse_mode="HTML"
    )
    await callback.answer()


# ============== ИЗМЕНЕНИЕ ИМЕНИ ==============

@router.callback_query(F.data == "profile:edit_name")
async def edit_name_start(callback: CallbackQuery, state: FSMContext):
    """Начать изменение имени"""
    await callback.message.edit_text("Введи новое имя:")
    await state.set_state(ProfileEdit.edit_name)
    await callback.answer()


@router.message(ProfileEdit.edit_name)
async def edit_name_finish(message: Message, state: FSMContext):
    """Сохранить новое имя"""
    models.update_user(message.from_user.id, name=message.text)
    await state.clear()

    await message.answer(
        f"✅ Имя изменено на: {message.text}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="profile:menu")]
        ])
    )


# ============== ИЗМЕНЕНИЕ УРОВНЯ ==============

@router.callback_query(F.data == "profile:edit_level")
async def edit_level_start(callback: CallbackQuery):
    """Начать изменение уровня"""
    await callback.message.edit_text(
        "⚠️ Изменение уровня изменит количество подходов в будущих тренировках.\n\n"
        "Выбери новый уровень подготовки:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Новичок", callback_data="edit_level:новичок")],
            [InlineKeyboardButton(text="Средний", callback_data="edit_level:средний")],
            [InlineKeyboardButton(text="Продвинутый", callback_data="edit_level:продвинутый")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="profile:menu")]
        ])
    )
    await callback.answer()


@router.callback_query(F.data.startswith("edit_level:"))
async def edit_level_finish(callback: CallbackQuery):
    """Сохранить новый уровень"""
    level = callback.data.split(":")[1]
    models.update_user(callback.from_user.id, level=level)

    await callback.message.edit_text(
        f"✅ Уровень изменен на: {level.capitalize()}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="profile:menu")]
        ])
    )
    await callback.answer()


# ============== ИЗМЕНЕНИЕ ЦЕЛИ ==============

@router.callback_query(F.data == "profile:edit_goal")
async def edit_goal_start(callback: CallbackQuery):
    """Начать изменение цели"""
    await callback.message.edit_text(
        "⚠️ Изменение цели изменит диапазон повторений в будущих тренировках.\n\n"
        "Выбери новую цель:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Сила", callback_data="edit_goal:сила")],
            [InlineKeyboardButton(text="Масса", callback_data="edit_goal:масса")],
            [InlineKeyboardButton(text="Похудение", callback_data="edit_goal:похудение")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="profile:menu")]
        ])
    )
    await callback.answer()


@router.callback_query(F.data.startswith("edit_goal:"))
async def edit_goal_finish(callback: CallbackQuery):
    """Сохранить новую цель"""
    goal = callback.data.split(":")[1]
    models.update_user(callback.from_user.id, goal=goal)

    await callback.message.edit_text(
        f"✅ Цель изменена на: {goal.capitalize()}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="profile:menu")]
        ])
    )
    await callback.answer()


# ============== ИЗМЕНЕНИЕ РЕЖИМА ==============

@router.callback_query(F.data == "profile:edit_mode")
async def edit_mode_start(callback: CallbackQuery):
    """Начать изменение режима"""
    await callback.message.edit_text(
        "⚠️ Изменение режима повлияет на структуру будущих тренировок.\n\n"
        "Выбери новый режим:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Сплит (3 раза)", callback_data="edit_mode:сплит")],
            [InlineKeyboardButton(text="Фулбади (2 раза)", callback_data="edit_mode:фулбади")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="profile:menu")]
        ])
    )
    await callback.answer()


@router.callback_query(F.data.startswith("edit_mode:"))
async def edit_mode_finish(callback: CallbackQuery):
    """Сохранить новый режим"""
    mode = callback.data.split(":")[1]
    models.update_user(callback.from_user.id, training_mode=mode)

    await callback.message.edit_text(
        f"✅ Режим изменен на: {mode.capitalize()}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="profile:menu")]
        ])
    )
    await callback.answer()


# ============== ИЗМЕНЕНИЕ БАЗОВЫХ УПРАЖНЕНИЙ ==============

@router.callback_query(F.data == "profile:edit_exercises")
async def edit_exercises_start(callback: CallbackQuery):
    """Начать изменение базовых упражнений"""
    await callback.message.edit_text(
        "Выбери группу мышц для изменения базового упражнения:",
        reply_markup=muscle_groups_kb()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("mg:"))
async def show_muscle_group_exercises(callback: CallbackQuery):
    """Показать текущее упражнение и варианты замены"""
    muscle_group = callback.data.split(":")[1]

    user = models.get_user_by_tg_id(callback.from_user.id)
    current_ex = models.get_user_base_exercise_by_group(user['id'], muscle_group)

    exercises = models.get_exercises_by_group(muscle_group, is_base=True)

    text = f"<b>{muscle_group.capitalize()}</b>\n\n"
    if current_ex:
        text += f"Текущее упражнение: {current_ex['name']} ({current_ex['max_weight']} кг)\n\n"
    text += "Выбери новое упражнение:"

    await callback.message.edit_text(
        text,
        reply_markup=exercises_kb(exercises, f"change_ex:{muscle_group}"),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("change_ex:"))
async def change_exercise(callback: CallbackQuery, state: FSMContext):
    """Запросить новый вес для выбранного упражнения"""
    parts = callback.data.split(":")
    muscle_group = parts[1]
    exercise_id = int(parts[2])

    exercise = models.get_exercise_by_id(exercise_id)

    await state.update_data(muscle_group=muscle_group, exercise_id=exercise_id)
    await state.set_state(ProfileEdit.edit_weight)

    await callback.message.edit_text(
        f"Упражнение: <b>{exercise['name']}</b>\n\n"
        f"Какой твой максимальный вес в этом упражнении? (в кг)",
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(ProfileEdit.edit_weight)
async def save_new_exercise(message: Message, state: FSMContext):
    """Сохранить новое базовое упражнение"""
    try:
        weight = int(message.text)
        if weight <= 0:
            raise ValueError
    except ValueError:
        await message.answer("Пожалуйста, введи корректное число (больше 0):")
        return

    data = await state.get_data()
    user = models.get_user_by_tg_id(message.from_user.id)

    models.add_user_base_exercise(
        user['id'],
        data['exercise_id'],
        weight,
        data['muscle_group']
    )

    await state.clear()

    exercise = models.get_exercise_by_id(data['exercise_id'])

    await message.answer(
        f"✅ Базовое упражнение для группы {data['muscle_group']} изменено на:\n"
        f"{exercise['name']} ({weight} кг)",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="profile:menu")]
        ])
    )


# ============== УДАЛЕНИЕ АККАУНТА ==============

@router.callback_query(F.data == "profile:delete")
async def delete_account_confirm(callback: CallbackQuery):
    """Подтверждение удаления аккаунта"""
    await callback.message.edit_text(
        "⚠️ <b>Внимание!</b>\n\n"
        "Ты уверен? Все данные будут удалены безвозвратно!\n\n"
        "Это действие нельзя отменить.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Да, удалить", callback_data="confirm:delete_account")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="profile:menu")]
        ]),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "confirm:delete_account")
async def delete_account_execute(callback: CallbackQuery):
    """Удалить аккаунт"""
    models.delete_user(callback.from_user.id)

    await callback.message.edit_text(
        "❌ Аккаунт удален.\n\n"
        "Для регистрации заново отправь /start"
    )
    await callback.answer()