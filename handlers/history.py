from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from database import models
from keyboards.main_kb import workout_history_kb, workout_detail_kb
from utils.formatting import format_workout_history_detail

router = Router()


@router.callback_query(F.data == "workout:history")
async def show_history(callback: CallbackQuery):
    """Показать историю тренировок"""
    user = models.get_user_by_tg_id(callback.from_user.id)
    workouts = models.get_user_workouts(user['id'], limit=10)

    if not workouts:
        await callback.message.edit_text(
            "📊 У тебя пока нет тренировок.\n\n"
            "Создай свою первую тренировку!",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="➕ Новая тренировка", callback_data="workout:new")],
                [InlineKeyboardButton(text="⬅️ Назад", callback_data="workout:menu")]
            ])
        )
        await callback.answer()
        return

    await callback.message.edit_text(
        "📊 <b>История тренировок</b>\n\n"
        "Выбери тренировку для просмотра:",
        reply_markup=workout_history_kb(workouts),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("wh:"))
async def show_workout_detail(callback: CallbackQuery):
    """Показать детали тренировки"""
    workout_id = int(callback.data.split(":")[1])

    workout = models.get_workout_by_id(workout_id)
    exercises = models.get_workout_exercises(workout_id)

    if not workout:
        await callback.answer("Тренировка не найдена!")
        return

    text = format_workout_history_detail(workout, exercises)

    await callback.message.edit_text(
        text,
        reply_markup=workout_detail_kb(workout_id),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("workout:delete:"))
async def delete_workout_confirm(callback: CallbackQuery):
    """Подтверждение удаления тренировки"""
    workout_id = int(callback.data.split(":")[2])
    workout = models.get_workout_by_id(workout_id)

    from utils.formatting import format_date
    date_str = format_date(workout['date'])

    await callback.message.edit_text(
        f"⚠️ Удалить тренировку от {date_str}?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"confirm:delete_workout:{workout_id}")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data=f"wh:{workout_id}")]
        ])
    )
    await callback.answer()


@router.callback_query(F.data.startswith("confirm:delete_workout:"))
async def delete_workout_execute(callback: CallbackQuery):
    """Удалить тренировку"""
    workout_id = int(callback.data.split(":")[2])

    models.delete_workout(workout_id)

    await callback.message.edit_text(
        "✅ Тренировка удалена",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ К истории", callback_data="workout:history")]
        ])
    )
    await callback.answer("Тренировка удалена")


@router.callback_query(F.data == "workout:delete_all")
async def delete_all_workouts_confirm(callback: CallbackQuery):
    """Подтверждение удаления всех тренировок"""
    await callback.message.edit_text(
        "⚠️ <b>Внимание!</b>\n\n"
        "Удалить ВСЕ тренировки?\n"
        "История будет потеряна навсегда!",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Да, удалить всё", callback_data="confirm:delete_all_workouts")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="workout:menu")]
        ]),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "confirm:delete_all_workouts")
async def delete_all_workouts_execute(callback: CallbackQuery):
    """Удалить все тренировки пользователя"""
    user = models.get_user_by_tg_id(callback.from_user.id)

    if not user:
        await callback.message.edit_text("❌ Ошибка: пользователь не найден")
        await callback.answer()
        return

    models.delete_all_user_workouts(user['id'])

    await callback.message.edit_text(
        "✅ Все тренировки удалены",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="workout:menu")]
        ])
    )
    await callback.answer("Все тренировки удалены")