from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import models
from services.excel_handler import import_from_excel, export_to_excel
from keyboards.main_kb import admin_menu_kb
from config import ADMIN_IDS
import os

router = Router()


# Состояния для админа
class AdminStates(StatesGroup):
    waiting_excel = State()
    adding_exercise_name = State()
    adding_exercise_group = State()
    adding_exercise_base = State()
    adding_exercise_coeff = State()
    adding_exercise_equipment = State()
    editing_exercise_field = State()


@router.message(F.text == "👨‍💼 Админ")
async def admin_menu(message: Message):
    """Админ меню"""
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("У тебя нет прав администратора!")
        return

    await message.answer(
        "👨‍💼 <b>Админ-панель</b>\n\nВыбери действие:",
        reply_markup=admin_menu_kb(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "admin:menu")
async def back_to_admin_menu(callback: CallbackQuery):
    """Вернуться в админ меню"""
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("У тебя нет прав!")
        return

    await callback.message.edit_text(
        "👨‍💼 <b>Админ-панель</b>\n\nВыбери действие:",
        reply_markup=admin_menu_kb(),
        parse_mode="HTML"
    )
    await callback.answer()


# ============== ИМПОРТ/ЭКСПОРТ ==============

@router.callback_query(F.data == "admin:import")
async def admin_import(callback: CallbackQuery, state: FSMContext):
    """Запрос файла для импорта"""
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("У тебя нет прав!")
        return

    await state.set_state(AdminStates.waiting_excel)
    await callback.message.edit_text(
        "📥 Пришли Excel файл с упражнениями для обновления базы."
    )
    await callback.answer()


@router.message(AdminStates.waiting_excel, F.document)
async def process_excel_import(message: Message, state: FSMContext):
    """Обработка Excel файла"""
    if message.from_user.id not in ADMIN_IDS:
        return

    document = message.document

    if not document.file_name.endswith(('.xlsx', '.xls')):
        await message.answer("Это не Excel файл! Пришли файл .xlsx или .xls")
        return

    # Скачиваем файл
    file = await message.bot.download(document)
    temp_path = f"temp_{document.file_name}"

    with open(temp_path, 'wb') as f:
        f.write(file.read())

    # Импортируем
    added, updated, deleted = import_from_excel(temp_path)

    # Удаляем временный файл
    os.remove(temp_path)

    await state.clear()
    await message.answer(
        f"✅ Импорт завершён!\n\n"
        f"Добавлено: {added}\n"
        f"Обновлено: {updated}\n"
        f"Удалено: {deleted}",
        reply_markup=admin_menu_kb()
    )


@router.callback_query(F.data == "admin:export")
async def admin_export(callback: CallbackQuery):
    """Экспорт упражнений в Excel"""
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("У тебя нет прав!")
        return

    filepath = export_to_excel()

    await callback.message.answer_document(
        FSInputFile(filepath),
        caption="📤 Экспорт всех упражнений"
    )

    os.remove(filepath)
    await callback.answer("Файл отправлен!")


# ============== ДОБАВЛЕНИЕ УПРАЖНЕНИЯ ==============

@router.callback_query(F.data == "admin:add_exercise")
async def admin_add_exercise_start(callback: CallbackQuery, state: FSMContext):
    """Начало добавления упражнения"""
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("У тебя нет прав!")
        return

    await state.set_state(AdminStates.adding_exercise_name)
    await callback.message.edit_text("Введи название упражнения:")
    await callback.answer()


@router.message(AdminStates.adding_exercise_name)
async def admin_add_exercise_name(message: Message, state: FSMContext):
    """Ввод названия"""
    await state.update_data(name=message.text)
    await state.set_state(AdminStates.adding_exercise_group)

    await message.answer(
        "Выбери группу мышц:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Грудь", callback_data="add_ex_group:грудь")],
            [InlineKeyboardButton(text="Плечи", callback_data="add_ex_group:плечи")],
            [InlineKeyboardButton(text="Ноги", callback_data="add_ex_group:ноги")],
            [InlineKeyboardButton(text="Спина", callback_data="add_ex_group:спина")],
            [InlineKeyboardButton(text="Бицепс", callback_data="add_ex_group:бицепс")],
            [InlineKeyboardButton(text="Трицепс", callback_data="add_ex_group:трицепс")],
            [InlineKeyboardButton(text="Пресс", callback_data="add_ex_group:пресс")],
        ])
    )


@router.callback_query(F.data.startswith("add_ex_group:"))
async def admin_add_exercise_group(callback: CallbackQuery, state: FSMContext):
    """Выбор группы мышц"""
    muscle_group = callback.data.split(":")[1]
    await state.update_data(muscle_group=muscle_group)
    await state.set_state(AdminStates.adding_exercise_base)

    await callback.message.edit_text(
        f"Группа: {muscle_group}\n\nЭто базовое упражнение?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Да (база)", callback_data="add_ex_base:1")],
            [InlineKeyboardButton(text="Нет (изоляция)", callback_data="add_ex_base:0")],
        ])
    )
    await callback.answer()


@router.callback_query(F.data.startswith("add_ex_base:"))
async def admin_add_exercise_base(callback: CallbackQuery, state: FSMContext):
    """Выбор базовое/изоляция"""
    is_base = bool(int(callback.data.split(":")[1]))
    await state.update_data(is_base=is_base)
    await state.set_state(AdminStates.adding_exercise_coeff)

    await callback.message.edit_text(
        f"Базовое: {'Да' if is_base else 'Нет'}\n\n"
        f"Введи коэффициент веса (например: 1.0 для базы, 0.45 для изоляции):"
    )
    await callback.answer()


@router.message(AdminStates.adding_exercise_coeff)
async def admin_add_exercise_coeff(message: Message, state: FSMContext):
    """Ввод коэффициента"""
    try:
        coeff = float(message.text.replace(',', '.'))
        await state.update_data(weight_coefficient=coeff)
        await state.set_state(AdminStates.adding_exercise_equipment)

        await message.answer(
            "Выбери тип оборудования:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="Штанга", callback_data="add_ex_equip:штанга")],
                [InlineKeyboardButton(text="Гантели", callback_data="add_ex_equip:гантели")],
                [InlineKeyboardButton(text="Тренажер", callback_data="add_ex_equip:тренажер")],
                [InlineKeyboardButton(text="Свой вес", callback_data="add_ex_equip:свой вес")],
            ])
        )
    except ValueError:
        await message.answer("Неверный формат! Введи число (например: 0.45 или 1.0):")


@router.callback_query(F.data.startswith("add_ex_equip:"))
async def admin_add_exercise_equipment(callback: CallbackQuery, state: FSMContext):
    """Выбор оборудования и сохранение"""
    equipment_type = callback.data.split(":", 1)[1]
    data = await state.get_data()

    # Добавляем упражнение в БД
    models.add_exercise(
        name=data['name'],
        muscle_group=data['muscle_group'],
        is_base=data['is_base'],
        weight_coefficient=data['weight_coefficient'],
        equipment_type=equipment_type
    )

    await state.clear()
    await callback.message.edit_text(
        f"✅ Упражнение добавлено!\n\n"
        f"Название: {data['name']}\n"
        f"Группа: {data['muscle_group']}\n"
        f"Тип: {'База' if data['is_base'] else 'Изоляция'}\n"
        f"Коэффициент: {data['weight_coefficient']}\n"
        f"Оборудование: {equipment_type}",
        reply_markup=admin_menu_kb()
    )
    await callback.answer("Упражнение добавлено!")


# ============== ПРОСМОТР И РЕДАКТИРОВАНИЕ ==============

@router.callback_query(F.data == "admin:exercises")
async def admin_exercises_groups(callback: CallbackQuery):
    """Список групп мышц"""
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("У тебя нет прав!")
        return

    await callback.message.edit_text(
        "📋 <b>Упражнения</b>\n\nВыбери группу мышц:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Грудь", callback_data="admin_ex_group:грудь")],
            [InlineKeyboardButton(text="Плечи", callback_data="admin_ex_group:плечи")],
            [InlineKeyboardButton(text="Ноги", callback_data="admin_ex_group:ноги")],
            [InlineKeyboardButton(text="Спина", callback_data="admin_ex_group:спина")],
            [InlineKeyboardButton(text="Бицепс", callback_data="admin_ex_group:бицепс")],
            [InlineKeyboardButton(text="Трицепс", callback_data="admin_ex_group:трицепс")],
            [InlineKeyboardButton(text="Пресс", callback_data="admin_ex_group:пресс")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="admin:menu")],
        ]),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_ex_group:"))
async def admin_exercises_list(callback: CallbackQuery):
    """Список упражнений группы"""
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("У тебя нет прав!")
        return

    muscle_group = callback.data.split(":")[1]
    exercises = models.get_exercises_by_group(muscle_group)

    if not exercises:
        await callback.answer("Упражнений не найдено!")
        return

    buttons = []
    for ex in exercises:
        type_emoji = "🔥" if ex['is_base'] else "💧"
        buttons.append([InlineKeyboardButton(
            text=f"{type_emoji} {ex['name']}",
            callback_data=f"admin_ex_view:{ex['id']}"
        )])

    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="admin:exercises")])

    await callback.message.edit_text(
        f"📋 <b>{muscle_group.capitalize()}</b>\n\n"
        f"Всего упражнений: {len(exercises)}\n"
        f"🔥 - базовое, 💧 - изоляция",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_ex_view:"))
async def admin_exercise_view(callback: CallbackQuery):
    """Просмотр упражнения"""
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("У тебя нет прав!")
        return

    exercise_id = int(callback.data.split(":")[1])
    exercise = models.get_exercise_by_id(exercise_id)

    if not exercise:
        await callback.answer("Упражнение не найдено!")
        return

    text = f"""<b>{exercise['name']}</b>

📊 Группа: {exercise['muscle_group']}
🏋️ Тип: {'Базовое' if exercise['is_base'] else 'Изоляция'}
⚖️ Коэффициент: {exercise['weight_coefficient']}
🛠 Оборудование: {exercise.get('equipment_type', 'не указано')}
"""

    if exercise.get('description'):
        text += f"\n📝 Описание: {exercise['description'][:100]}..."
    else:
        text += f"\n📝 Описание: не указано"

    if exercise.get('video_file_id'):
        text += f"\n🎥 Видео: прикреплено"
    else:
        text += f"\n🎥 Видео: не прикреплено"

    await callback.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✏️ Название", callback_data=f"admin_ex_edit:{exercise_id}:name")],
            [InlineKeyboardButton(text="✏️ Группа мышц", callback_data=f"admin_ex_edit:{exercise_id}:muscle_group")],
            [InlineKeyboardButton(text="✏️ Тип (база/изоляция)", callback_data=f"admin_ex_edit:{exercise_id}:is_base")],
            [InlineKeyboardButton(text="✏️ Коэффициент",
                                  callback_data=f"admin_ex_edit:{exercise_id}:weight_coefficient")],
            [InlineKeyboardButton(text="✏️ Оборудование", callback_data=f"admin_ex_edit:{exercise_id}:equipment_type")],
            [InlineKeyboardButton(text="📝 Описание", callback_data=f"admin_ex_edit:{exercise_id}:description")],
            [InlineKeyboardButton(text="🎥 Видео", callback_data=f"admin_ex_edit:{exercise_id}:video")],
            [InlineKeyboardButton(text="🗑 Удалить", callback_data=f"admin_ex_delete:{exercise_id}")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data=f"admin_ex_group:{exercise['muscle_group']}")],
        ]),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_ex_edit:"))
async def admin_exercise_edit(callback: CallbackQuery, state: FSMContext):
    """Начало редактирования поля"""
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("У тебя нет прав!")
        return

    parts = callback.data.split(":")
    exercise_id = int(parts[1])
    field = parts[2]

    exercise = models.get_exercise_by_id(exercise_id)

    if field == "muscle_group":
        await callback.message.edit_text(
            f"Текущая группа: {exercise['muscle_group']}\n\nВыбери новую:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="Грудь", callback_data=f"admin_ex_save:{exercise_id}:muscle_group:грудь")],
                [InlineKeyboardButton(text="Плечи", callback_data=f"admin_ex_save:{exercise_id}:muscle_group:плечи")],
                [InlineKeyboardButton(text="Ноги", callback_data=f"admin_ex_save:{exercise_id}:muscle_group:ноги")],
                [InlineKeyboardButton(text="Спина", callback_data=f"admin_ex_save:{exercise_id}:muscle_group:спина")],
                [InlineKeyboardButton(text="Бицепс", callback_data=f"admin_ex_save:{exercise_id}:muscle_group:бицепс")],
                [InlineKeyboardButton(text="Трицепс",
                                      callback_data=f"admin_ex_save:{exercise_id}:muscle_group:трицепс")],
                [InlineKeyboardButton(text="Пресс", callback_data=f"admin_ex_save:{exercise_id}:muscle_group:пресс")],
                [InlineKeyboardButton(text="❌ Отмена", callback_data=f"admin_ex_view:{exercise_id}")],
            ])
        )
    elif field == "is_base":
        await callback.message.edit_text(
            f"Текущий тип: {'Базовое' if exercise['is_base'] else 'Изоляция'}\n\nВыбери новый:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="Базовое", callback_data=f"admin_ex_save:{exercise_id}:is_base:1")],
                [InlineKeyboardButton(text="Изоляция", callback_data=f"admin_ex_save:{exercise_id}:is_base:0")],
                [InlineKeyboardButton(text="❌ Отмена", callback_data=f"admin_ex_view:{exercise_id}")],
            ])
        )
    elif field == "equipment_type":
        await callback.message.edit_text(
            f"Текущее оборудование: {exercise.get('equipment_type', 'не указано')}\n\nВыбери новое:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="Штанга",
                                      callback_data=f"admin_ex_save:{exercise_id}:equipment_type:штанга")],
                [InlineKeyboardButton(text="Гантели",
                                      callback_data=f"admin_ex_save:{exercise_id}:equipment_type:гантели")],
                [InlineKeyboardButton(text="Тренажер",
                                      callback_data=f"admin_ex_save:{exercise_id}:equipment_type:тренажер")],
                [InlineKeyboardButton(text="Свой вес",
                                      callback_data=f"admin_ex_save:{exercise_id}:equipment_type:свой вес")],
                [InlineKeyboardButton(text="❌ Отмена", callback_data=f"admin_ex_view:{exercise_id}")],
            ])
        )
    elif field == "video":
        await state.update_data(exercise_id=exercise_id, field='video_file_id')
        await state.set_state(AdminStates.editing_exercise_field)
        await callback.message.edit_text(
            f"Пришли видео с техникой выполнения.\n\n"
            f"Или отправь 0 чтобы удалить текущее видео."
        )
    else:
        # Для name, weight_coefficient и description - текстовый ввод
        await state.update_data(exercise_id=exercise_id, field=field)
        await state.set_state(AdminStates.editing_exercise_field)

        if field == "name":
            await callback.message.edit_text(f"Текущее название: {exercise['name']}\n\nВведи новое название:")
        elif field == "weight_coefficient":
            await callback.message.edit_text(
                f"Текущий коэффициент: {exercise['weight_coefficient']}\n\nВведи новый коэффициент:")
        elif field == "description":
            current_desc = exercise.get('description', 'не указано')
            await callback.message.edit_text(
                f"Текущее описание: {current_desc}\n\nВведи новое описание (или 0 чтобы удалить):")

    await callback.answer()


@router.message(AdminStates.editing_exercise_field)
async def admin_exercise_save_text(message: Message, state: FSMContext):
    """Сохранение текстового поля или видео"""
    data = await state.get_data()
    exercise_id = data['exercise_id']
    field = data['field']

    if field == "video_file_id":
        if message.video:
            value = message.video.file_id
        elif message.text == "0":
            value = None
        else:
            await message.answer("Пришли видео или 0 для удаления!")
            return
    elif field == "description":
        if message.text == "0":
            value = None
        else:
            value = message.text
    elif field == "weight_coefficient":
        try:
            value = float(message.text.replace(',', '.'))
        except ValueError:
            await message.answer("Неверный формат! Введи число:")
            return
    else:
        value = message.text

    models.update_exercise(exercise_id, **{field: value})
    await state.clear()

    await message.answer(
        f"✅ Обновлено!",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ К упражнению", callback_data=f"admin_ex_view:{exercise_id}")]
        ])
    )


@router.callback_query(F.data.startswith("admin_ex_save:"))
async def admin_exercise_save(callback: CallbackQuery):
    """Сохранение изменений (кнопки)"""
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("У тебя нет прав!")
        return

    parts = callback.data.split(":")
    exercise_id = int(parts[1])
    field = parts[2]
    value = parts[3]

    if field == "is_base":
        value = bool(int(value))

    models.update_exercise(exercise_id, **{field: value})

    await callback.answer("✅ Сохранено!")

    # Возвращаемся к просмотру
    exercise = models.get_exercise_by_id(exercise_id)

    text = f"""<b>{exercise['name']}</b>

📊 Группа: {exercise['muscle_group']}
🏋️ Тип: {'Базовое' if exercise['is_base'] else 'Изоляция'}
⚖️ Коэффициент: {exercise['weight_coefficient']}
🛠 Оборудование: {exercise.get('equipment_type', 'не указано')}
"""

    if exercise.get('description'):
        text += f"\n📝 Описание: {exercise['description'][:100]}..."
    else:
        text += f"\n📝 Описание: не указано"

    if exercise.get('video_file_id'):
        text += f"\n🎥 Видео: прикреплено"
    else:
        text += f"\n🎥 Видео: не прикреплено"

    await callback.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✏️ Название", callback_data=f"admin_ex_edit:{exercise_id}:name")],
            [InlineKeyboardButton(text="✏️ Группа мышц", callback_data=f"admin_ex_edit:{exercise_id}:muscle_group")],
            [InlineKeyboardButton(text="✏️ Тип (база/изоляция)", callback_data=f"admin_ex_edit:{exercise_id}:is_base")],
            [InlineKeyboardButton(text="✏️ Коэффициент",
                                  callback_data=f"admin_ex_edit:{exercise_id}:weight_coefficient")],
            [InlineKeyboardButton(text="✏️ Оборудование", callback_data=f"admin_ex_edit:{exercise_id}:equipment_type")],
            [InlineKeyboardButton(text="📝 Описание", callback_data=f"admin_ex_edit:{exercise_id}:description")],
            [InlineKeyboardButton(text="🎥 Видео", callback_data=f"admin_ex_edit:{exercise_id}:video")],
            [InlineKeyboardButton(text="🗑 Удалить", callback_data=f"admin_ex_delete:{exercise_id}")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data=f"admin_ex_group:{exercise['muscle_group']}")],
        ]),
        parse_mode="HTML"
    )


@router.callback_query(F.data.startswith("admin_ex_delete:"))
async def admin_exercise_delete_confirm(callback: CallbackQuery):
    """Подтверждение удаления"""
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("У тебя нет прав!")
        return

    exercise_id = int(callback.data.split(":")[1])
    exercise = models.get_exercise_by_id(exercise_id)

    await callback.message.edit_text(
        f"⚠️ Удалить упражнение <b>{exercise['name']}</b>?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"admin_ex_delete_confirm:{exercise_id}")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data=f"admin_ex_view:{exercise_id}")],
        ]),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_ex_delete_confirm:"))
async def admin_exercise_delete_execute(callback: CallbackQuery):
    """Удаление упражнения"""
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("У тебя нет прав!")
        return

    exercise_id = int(callback.data.split(":")[1])
    exercise = models.get_exercise_by_id(exercise_id)
    muscle_group = exercise['muscle_group']

    models.delete_exercise(exercise_id)

    await callback.message.edit_text(
        "✅ Упражнение удалено!",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ К списку", callback_data=f"admin_ex_group:{muscle_group}")]
        ])
    )
    await callback.answer("Упражнение удалено!")