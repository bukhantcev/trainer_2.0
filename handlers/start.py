from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import models
from keyboards.main_kb import *
import config

router = Router()


# Состояния для анкеты
class Registration(StatesGroup):
    name = State()
    level = State()
    training_mode = State()
    exercises = State()  # Выбор базовых упражнений
    exercise_weight = State()  # Ввод максимального веса
    goal = State()


# Временное хранилище для выбора упражнений
user_temp_data = {}


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    """Обработка команды /start"""

    # Проверяем наличие пользователя
    user = models.get_user_by_tg_id(message.from_user.id)

    if user:
        # Пользователь уже зарегистрирован
        is_admin = message.from_user.id in config.ADMIN_IDS
        await message.answer(
            f"Привет, {user['name']}! 👋\nВыбери действие:",
            reply_markup=main_menu_kb(is_admin)
        )
    else:
        # Начинаем регистрацию
        await message.answer(
            "Привет! 👋 Давай настроим твою программу тренировок.\n\n"
            "Как тебя зовут?"
        )
        await state.set_state(Registration.name)


@router.message(Registration.name)
async def process_name(message: Message, state: FSMContext):
    """Обработка имени"""
    await state.update_data(name=message.text)
    await message.answer(
        "Отлично! Какой у тебя уровень подготовки?",
        reply_markup=level_kb()
    )
    await state.set_state(Registration.level)


@router.callback_query(Registration.level, F.data.startswith("level:"))
async def process_level(callback: CallbackQuery, state: FSMContext):
    """Обработка уровня подготовки"""
    level = callback.data.split(":")[1]
    await state.update_data(level=level)

    await callback.message.edit_text(
        f"Уровень: {level.capitalize()} ✅\n\n"
        "Выбери режим тренировок:",
        reply_markup=training_mode_kb()
    )
    await state.set_state(Registration.training_mode)
    await callback.answer()


@router.callback_query(Registration.training_mode, F.data.startswith("mode:"))
async def process_mode(callback: CallbackQuery, state: FSMContext):
    """Обработка режима тренировок"""
    mode = callback.data.split(":")[1]
    await state.update_data(training_mode=mode)

    # Начинаем выбор базовых упражнений
    user_temp_data[callback.from_user.id] = {
        'current_group_index': 0,
        'exercises': {}
    }

    await callback.message.edit_text(
        f"Режим: {mode.capitalize()} ✅\n\n"
        "Теперь выбери базовые упражнения для каждой группы мышц."
    )

    # Показываем первую группу мышц
    await show_exercise_selection(callback.message, callback.from_user.id, state)
    await state.set_state(Registration.exercises)
    await callback.answer()


async def show_exercise_selection(message: Message, user_id: int, state: FSMContext):
    """Показать выбор упражнения для текущей группы мышц"""
    if user_id not in user_temp_data:
        await message.answer("❌ Ошибка! Начни регистрацию заново: /start")
        await state.clear()
        return

    temp = user_temp_data[user_id]
    groups = config.MUSCLE_GROUPS[:-1]  # Без пресса

    if temp['current_group_index'] >= len(groups):
        # Все группы пройдены - переходим к цели
        print(f"[DEBUG] Все группы пройдены, переход к цели")
        await message.answer(
            "Отлично! Базовые упражнения выбраны ✅\n\n"
            "Какая твоя цель?",
            reply_markup=goal_kb()
        )
        await state.set_state(Registration.goal)
        return

    current_group = groups[temp['current_group_index']]
    exercises = models.get_exercises_by_group(current_group, is_base=True)

    if not exercises:
        print(f"[DEBUG] Нет упражнений для группы {current_group}, пропускаем")
        # Нет упражнений - пропускаем группу
        temp['current_group_index'] += 1
        await show_exercise_selection(message, user_id, state)
        return

    print(f"[DEBUG] Показываем упражнения для группы: {current_group}")
    await message.answer(
        f"Выбери базовое упражнение для группы: <b>{current_group.capitalize()}</b>",
        reply_markup=exercises_kb(exercises, "reg_ex"),
        parse_mode="HTML"
    )
    # УСТАНАВЛИВАЕМ ПРАВИЛЬНОЕ СОСТОЯНИЕ!
    await state.set_state(Registration.exercises)


@router.callback_query(Registration.exercises, F.data.startswith("reg_ex:"))
async def process_exercise_choice(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора упражнения"""
    print(f"[DEBUG] process_exercise_choice вызван! callback.data = {callback.data}")

    exercise_id = int(callback.data.split(":")[1])
    exercise = models.get_exercise_by_id(exercise_id)

    print(f"[DEBUG] Выбрано упражнение: {exercise}")

    if not exercise:
        await callback.answer("Ошибка! Попробуй еще раз.")
        return

    # Сохраняем выбранное упражнение
    if callback.from_user.id not in user_temp_data:
        print(f"[DEBUG] ОШИБКА: user_temp_data потерян!")
        await callback.message.edit_text("❌ Ошибка! Начни регистрацию заново: /start")
        await state.clear()
        await callback.answer()
        return

    temp = user_temp_data[callback.from_user.id]
    temp['current_exercise'] = exercise

    print(f"[DEBUG] Сохранено в temp: {temp}")

    await callback.message.edit_text(
        f"Упражнение: <b>{exercise['name']}</b> ✅\n\n"
        f"Какой твой максимальный вес в этом упражнении? (в кг)",
        parse_mode="HTML"
    )

    await state.set_state(Registration.exercise_weight)
    await callback.answer()


@router.message(Registration.exercise_weight)
async def process_exercise_weight(message: Message, state: FSMContext):
    """Обработка веса для упражнения"""

    print(f"[DEBUG] process_exercise_weight вызван, текст: {message.text}")

    try:
        weight = int(message.text)
        if weight <= 0:
            raise ValueError
    except ValueError:
        await message.answer("Пожалуйста, введи корректное число (больше 0):")
        return

    if message.from_user.id not in user_temp_data:
        print(f"[DEBUG] ОШИБКА: user_temp_data потерян в process_exercise_weight!")
        await message.answer("❌ Ошибка! Начни регистрацию заново: /start")
        await state.clear()
        return

    # Сохраняем упражнение с весом
    temp = user_temp_data[message.from_user.id]
    exercise = temp.get('current_exercise')

    if not exercise:
        print(f"[DEBUG] ОШИБКА: current_exercise отсутствует в temp!")
        await message.answer("❌ Ошибка! Начни регистрацию заново: /start")
        await state.clear()
        return

    temp['exercises'][exercise['muscle_group']] = {
        'exercise_id': exercise['id'],
        'max_weight': weight
    }

    print(f"[DEBUG] Сохранено: {exercise['muscle_group']} = {weight}кг")
    print(f"[DEBUG] Всего сохранено упражнений: {len(temp['exercises'])}")
    print(f"[DEBUG] current_group_index ДО инкремента: {temp['current_group_index']}")

    # Переходим к следующей группе
    temp['current_group_index'] += 1

    print(f"[DEBUG] current_group_index ПОСЛЕ инкремента: {temp['current_group_index']}")
    print(f"[DEBUG] len(MUSCLE_GROUPS[:-1]): {len(config.MUSCLE_GROUPS[:-1])}")

    # Отправляем подтверждение
    sent_msg = await message.answer(f"Вес: {weight} кг ✅")

    # Показываем следующую группу
    await show_exercise_selection(sent_msg, message.from_user.id, state)


async def ask_goal(message: Message, state: FSMContext):
    """Запросить цель тренировок"""
    await message.answer(
        "Отлично! Базовые упражнения выбраны ✅\n\n"
        "Какая твоя цель?",
        reply_markup=goal_kb()
    )
    await state.set_state(Registration.goal)


@router.callback_query(Registration.goal, F.data.startswith("goal:"))
async def process_goal(callback: CallbackQuery, state: FSMContext):
    """Обработка цели и завершение регистрации"""
    print(f"[DEBUG] process_goal вызван! callback.data = {callback.data}")

    goal = callback.data.split(":")[1]
    print(f"[DEBUG] Выбрана цель: {goal}")

    # Получаем все данные
    data = await state.get_data()
    print(f"[DEBUG] Данные из state: {data}")
    data['goal'] = goal

    # Проверяем наличие временных данных
    if callback.from_user.id not in user_temp_data:
        print(f"[DEBUG] ОШИБКА: user_temp_data не найден для {callback.from_user.id}")
        await callback.message.edit_text("❌ Ошибка! Начни регистрацию заново: /start")
        await state.clear()
        await callback.answer()
        return

    temp = user_temp_data[callback.from_user.id]
    print(f"[DEBUG] Временные данные: {temp}")

    # Создаем пользователя
    try:
        user_id = models.create_user(
            callback.from_user.id,
            data['name'],
            data['level'],
            data['training_mode'],
            data['goal']
        )
        print(f"[DEBUG] Пользователь создан с ID: {user_id}")

        # Сохраняем базовые упражнения
        for muscle_group, ex_data in temp['exercises'].items():
            models.add_user_base_exercise(
                user_id,
                ex_data['exercise_id'],
                ex_data['max_weight'],
                muscle_group
            )
            print(f"[DEBUG] Добавлено базовое упражнение для {muscle_group}")

        # Очищаем временные данные
        del user_temp_data[callback.from_user.id]
        await state.clear()
        print(f"[DEBUG] Регистрация завершена успешно!")

        is_admin = callback.from_user.id in config.ADMIN_IDS

        await callback.message.edit_text(
            f"🎉 Отлично, {data['name']}! Анкета заполнена.\n\n"
            f"Теперь можешь начинать тренировки! 💪"
        )
        await callback.message.answer(
            "Выбери действие:",
            reply_markup=main_menu_kb(is_admin)
        )
        await callback.answer()

    except Exception as e:
        print(f"[DEBUG] ОШИБКА при создании пользователя: {e}")
        await callback.message.edit_text(f"❌ Ошибка: {e}\n\nПопробуй /start")
        await state.clear()
        await callback.answer()