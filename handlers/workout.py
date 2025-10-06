from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import models
from keyboards.main_kb import *
from utils.formatting import *
from services.planner_fullbody import generate_fullbody_workout
from services.planner_split import generate_split_workout, get_recommended_split_pair
import config

router = Router()


# Состояния
class WorkoutState(StatesGroup):
    entering_reps = State()


@router.message(F.text == "💪 Тренировки")
async def workouts_menu(message: Message):
    """Меню тренировок"""
    await message.answer(
        "💪 <b>Тренировки</b>\n\nВыбери действие:",
        reply_markup=workouts_menu_kb(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "workout:menu")
async def back_to_workouts_menu(callback: CallbackQuery):
    """Вернуться в меню тренировок"""
    await callback.message.edit_text(
        "💪 <b>Тренировки</b>\n\nВыбери действие:",
        reply_markup=workouts_menu_kb(),
        parse_mode="HTML"
    )
    await callback.answer()


# ============== НОВАЯ ТРЕНИРОВКА ==============

@router.callback_query(F.data == "workout:new")
async def new_workout(callback: CallbackQuery):
    """Создать новую тренировку"""
    user = models.get_user_by_tg_id(callback.from_user.id)

    if user['training_mode'] == 'фулбади':
        # Fullbody - сразу генерируем
        workout_id = generate_fullbody_workout(user['id'], user)
        await show_workout_exercises(callback.message, workout_id)
    else:
        # Сплит - выбор пары
        pair_index, (main, secondary) = get_recommended_split_pair(user['id'])

        await callback.message.edit_text(
            f"<b>Следующая тренировка:</b>\n"
            f"{main.capitalize()} + {secondary.capitalize()}\n\n"
            f"Или выбери другую пару:",
            reply_markup=split_pairs_kb(),
            parse_mode="HTML"
        )

    await callback.answer()


@router.callback_query(F.data.startswith("split:"))
async def generate_split(callback: CallbackQuery):
    """Генерация сплит тренировки"""
    pair_index = int(callback.data.split(":")[1])
    user = models.get_user_by_tg_id(callback.from_user.id)

    workout_id = generate_split_workout(user['id'], user, pair_index)
    await show_workout_exercises(callback.message, workout_id)
    await callback.answer()


async def show_workout_exercises(message: Message, workout_id: int):
    """Показать список упражнений тренировки"""
    exercises = models.get_workout_exercises(workout_id)

    if not exercises:
        await message.edit_text("Ошибка создания тренировки!")
        return

    await message.edit_text(
        "✅ Тренировка создана!\n\n"
        "Выбери упражнение для выполнения:",
        reply_markup=workout_exercises_kb(exercises, workout_id)
    )


# ============== ПРОСМОТР УПРАЖНЕНИЯ ==============

@router.callback_query(F.data.startswith("wex:") & ~F.data.startswith("wex_"))
async def view_exercise(callback: CallbackQuery):
    """Просмотр деталей упражнения"""
    parts = callback.data.split(":")
    workout_id = int(parts[1])
    exercise_id = int(parts[2])

    # Получаем все подходы этого упражнения
    all_exercises = models.get_workout_exercises(workout_id)
    exercise_sets = [e for e in all_exercises if e['exercise_id'] == exercise_id]

    if not exercise_sets:
        await callback.answer("Упражнение не найдено!")
        return

    exercise = models.get_exercise_by_id(exercise_id)
    user = models.get_user_by_tg_id(callback.from_user.id)

    # Форматируем детали
    rest_time = config.REST_TIME[user['goal']]
    text = format_exercise_details(exercise, exercise_sets, rest_time)

    # Проверяем наличие видео/описания
    has_tech = exercise.get('video_file_id') or exercise.get('description')

    await callback.message.edit_text(
        text,
        reply_markup=exercise_actions_kb(workout_id, exercise_id, has_tech),
        parse_mode="HTML"
    )
    await callback.answer()


# ============== ТЕХНИКА ВЫПОЛНЕНИЯ ==============

@router.callback_query(F.data.startswith("wex_tech:"))
async def show_technique(callback: CallbackQuery):
    """Показать технику выполнения"""
    parts = callback.data.split(":")
    workout_id = int(parts[1])
    exercise_id = int(parts[2])

    exercise = models.get_exercise_by_id(exercise_id)

    if exercise.get('video_file_id'):
        # Отправляем видео
        caption = exercise.get('description', '')
        await callback.message.answer_video(
            video=exercise['video_file_id'],
            caption=caption if caption else None
        )
    elif exercise.get('description'):
        # Отправляем только текст
        await callback.message.answer(exercise['description'])
    else:
        await callback.answer("Техника не найдена!")
        return

    await callback.answer("📹 Техника выполнения")


# ============== ВЫПОЛНЕНО ==============

@router.callback_query(F.data.startswith("wex_done:"))
async def exercise_done(callback: CallbackQuery):
    """Упражнение выполнено полностью - записываем целевые повторения"""
    parts = callback.data.split(":")
    workout_id = int(parts[1])
    exercise_id = int(parts[2])

    # Получаем все подходы
    all_exercises = models.get_workout_exercises(workout_id)
    exercise_sets = [e for e in all_exercises if e['exercise_id'] == exercise_id]

    # Записываем что выполнил целевые повторения
    actual_reps = [s['target_reps'] for s in exercise_sets]
    models.update_workout_exercise_reps(workout_id, exercise_id, actual_reps)

    await callback.answer("Отлично!")

    # Возвращаемся к списку упражнений
    exercises = models.get_workout_exercises(workout_id)
    await callback.message.edit_text(
        "Выбери следующее упражнение:",
        reply_markup=workout_exercises_kb(exercises, workout_id)
    )


# ============== НЕ ВЫПОЛНЕНО ==============

@router.callback_query(F.data.startswith("wex_skip:"))
async def exercise_not_done(callback: CallbackQuery, state: FSMContext):
    """Не выполнено полностью - запрос фактических повторений"""
    parts = callback.data.split(":")
    workout_id = int(parts[1])
    exercise_id = int(parts[2])

    # Получаем количество подходов
    all_exercises = models.get_workout_exercises(workout_id)
    exercise_sets = [e for e in all_exercises if e['exercise_id'] == exercise_id]
    sets_count = len(exercise_sets)

    await state.update_data(workout_id=workout_id, exercise_id=exercise_id, sets_count=sets_count)
    await state.set_state(WorkoutState.entering_reps)

    await callback.message.edit_text(
        f"Пришли количество выполненных повторений через пробел\n"
        f"(например: 10 9 8)\n\n"
        f"Нужно {sets_count} чисел для {sets_count} подходов.\n"
        f"Если не делал подход - пиши 0"
    )
    await callback.answer()


@router.message(WorkoutState.entering_reps)
async def save_reps(message: Message, state: FSMContext):
    """Сохранить фактические повторения"""
    data = await state.get_data()
    workout_id = data['workout_id']
    exercise_id = data['exercise_id']
    sets_count = data['sets_count']

    # Парсим ввод
    try:
        reps_list = [int(x) for x in message.text.split()]

        if len(reps_list) != sets_count:
            # Удаляем сообщение пользователя
            await message.delete()
            await message.answer(
                f"Неверный формат!\n"
                f"Нужно {sets_count} чисел, а ты прислал {len(reps_list)}.\n\n"
                f"Попробуй еще раз:"
            )
            return

        if any(r < 0 for r in reps_list):
            await message.delete()
            await message.answer("Повторения не могут быть отрицательными. Попробуй еще раз:")
            return

    except ValueError:
        await message.delete()
        await message.answer(
            f"Неверный формат! Пришли {sets_count} чисел через пробел.\n"
            f"Например: 10 9 8"
        )
        return

    # Сохраняем результаты
    models.update_workout_exercise_reps(workout_id, exercise_id, reps_list)

    await state.clear()

    # Удаляем сообщение пользователя
    await message.delete()

    # Возвращаемся к списку упражнений
    exercises = models.get_workout_exercises(workout_id)
    await message.answer(
        "Результаты сохранены!\n\nВыбери следующее упражнение:",
        reply_markup=workout_exercises_kb(exercises, workout_id)
    )


# ============== ВОЗВРАТ К СПИСКУ ==============

@router.callback_query(F.data.startswith("workout:view:"))
async def back_to_workout(callback: CallbackQuery):
    """Вернуться к списку упражнений"""
    workout_id = int(callback.data.split(":")[2])
    exercises = models.get_workout_exercises(workout_id)

    await callback.message.edit_text(
        "Выбери упражнение:",
        reply_markup=workout_exercises_kb(exercises, workout_id)
    )
    await callback.answer()


# ============== ЗАВЕРШЕНИЕ ТРЕНИРОВКИ ==============

@router.callback_query(F.data.startswith("workout:finish:"))
async def finish_workout_check(callback: CallbackQuery):
    """Проверка перед завершением тренировки"""
    workout_id = int(callback.data.split(":")[2])
    exercises = models.get_workout_exercises(workout_id)

    # Проверяем есть ли невыполненные упражнения
    has_incomplete = any(e.get('actual_reps') is None for e in exercises)

    if has_incomplete:
        await callback.message.edit_text(
            "⚠️ Остались невыполненные упражнения!\n\n"
            "Завершить тренировку?",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="✅ Да, завершить", callback_data=f"workout:finish_confirm:{workout_id}")],
                [InlineKeyboardButton(text="❌ Продолжить", callback_data=f"workout:view:{workout_id}")]
            ])
        )
    else:
        await finish_workout(callback, workout_id)

    await callback.answer()


@router.callback_query(F.data.startswith("workout:finish_confirm:"))
async def finish_workout(callback: CallbackQuery, workout_id: int = None):
    """Завершить тренировку и показать статистику"""
    if workout_id is None:
        workout_id = int(callback.data.split(":")[2])

    exercises = models.get_workout_exercises(workout_id)

    # Форматируем статистику
    stats_text = format_workout_stats(exercises)

    await callback.message.edit_text(
        stats_text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="workout:menu")]
        ]),
        parse_mode="HTML"
    )
    await callback.answer("🎉 Тренировка завершена!")