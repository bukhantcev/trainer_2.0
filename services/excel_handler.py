import pandas as pd
import openpyxl
from database import models
from datetime import datetime

TEMPLATE_FILE = 'exercises_template.xlsx'

# Минимальный набор упражнений для шаблона
INITIAL_EXERCISES = [
    # БАЗОВЫЕ УПРАЖНЕНИЯ
    {'name': 'Жим штанги лежа', 'muscle_group': 'грудь', 'is_base': True, 'weight_coefficient': 1.0,
     'equipment_type': 'штанга', 'description': None, 'video_file_id': None},
    {'name': 'Жим гантелей лежа', 'muscle_group': 'грудь', 'is_base': True, 'weight_coefficient': 1.0,
     'equipment_type': 'гантели', 'description': None, 'video_file_id': None},
    {'name': 'Отжимания на брусьях', 'muscle_group': 'грудь', 'is_base': True, 'weight_coefficient': 1.0,
     'equipment_type': 'свой вес', 'description': None, 'video_file_id': None},

    {'name': 'Жим штанги стоя', 'muscle_group': 'плечи', 'is_base': True, 'weight_coefficient': 1.0,
     'equipment_type': 'штанга', 'description': None, 'video_file_id': None},
    {'name': 'Жим гантелей сидя', 'muscle_group': 'плечи', 'is_base': True, 'weight_coefficient': 1.0,
     'equipment_type': 'гантели', 'description': None, 'video_file_id': None},

    {'name': 'Приседания со штангой', 'muscle_group': 'ноги', 'is_base': True, 'weight_coefficient': 1.0,
     'equipment_type': 'штанга', 'description': None, 'video_file_id': None},
    {'name': 'Жим ногами', 'muscle_group': 'ноги', 'is_base': True, 'weight_coefficient': 1.0,
     'equipment_type': 'тренажер', 'description': None, 'video_file_id': None},

    {'name': 'Становая тяга', 'muscle_group': 'спина', 'is_base': True, 'weight_coefficient': 1.0,
     'equipment_type': 'штанга', 'description': None, 'video_file_id': None},
    {'name': 'Подтягивания', 'muscle_group': 'спина', 'is_base': True, 'weight_coefficient': 1.0,
     'equipment_type': 'свой вес', 'description': None, 'video_file_id': None},
    {'name': 'Тяга штанги в наклоне', 'muscle_group': 'спина', 'is_base': True, 'weight_coefficient': 1.0,
     'equipment_type': 'штанга', 'description': None, 'video_file_id': None},

    {'name': 'Подъем штанги на бицепс', 'muscle_group': 'бицепс', 'is_base': True, 'weight_coefficient': 1.0,
     'equipment_type': 'штанга', 'description': None, 'video_file_id': None},
    {'name': 'Подъем гантелей на бицепс', 'muscle_group': 'бицепс', 'is_base': True, 'weight_coefficient': 1.0,
     'equipment_type': 'гантели', 'description': None, 'video_file_id': None},

    {'name': 'Жим узким хватом', 'muscle_group': 'трицепс', 'is_base': True, 'weight_coefficient': 1.0,
     'equipment_type': 'штанга', 'description': None, 'video_file_id': None},
    {'name': 'Отжимания на брусьях на трицепс', 'muscle_group': 'трицепс', 'is_base': True, 'weight_coefficient': 1.0,
     'equipment_type': 'свой вес', 'description': None, 'video_file_id': None},

    # ИЗОЛИРУЮЩИЕ УПРАЖНЕНИЯ
    # Грудь
    {'name': 'Разводка гантелей лежа', 'muscle_group': 'грудь', 'is_base': False, 'weight_coefficient': 0.45,
     'equipment_type': 'гантели', 'description': None, 'video_file_id': None},
    {'name': 'Кроссовер', 'muscle_group': 'грудь', 'is_base': False, 'weight_coefficient': 0.4,
     'equipment_type': 'тренажер', 'description': None, 'video_file_id': None},
    {'name': 'Баттерфляй', 'muscle_group': 'грудь', 'is_base': False, 'weight_coefficient': 0.5,
     'equipment_type': 'тренажер', 'description': None, 'video_file_id': None},

    # Плечи
    {'name': 'Махи гантелей в стороны', 'muscle_group': 'плечи', 'is_base': False, 'weight_coefficient': 0.35,
     'equipment_type': 'гантели', 'description': None, 'video_file_id': None},
    {'name': 'Махи в наклоне', 'muscle_group': 'плечи', 'is_base': False, 'weight_coefficient': 0.3,
     'equipment_type': 'гантели', 'description': None, 'video_file_id': None},
    {'name': 'Подъем перед собой', 'muscle_group': 'плечи', 'is_base': False, 'weight_coefficient': 0.35,
     'equipment_type': 'гантели', 'description': None, 'video_file_id': None},
    {'name': 'Тяга к подбородку', 'muscle_group': 'плечи', 'is_base': False, 'weight_coefficient': 0.5,
     'equipment_type': 'штанга', 'description': None, 'video_file_id': None},

    # Ноги
    {'name': 'Сгибания ног лежа', 'muscle_group': 'ноги', 'is_base': False, 'weight_coefficient': 0.55,
     'equipment_type': 'тренажер', 'description': None, 'video_file_id': None},
    {'name': 'Разгибания ног сидя', 'muscle_group': 'ноги', 'is_base': False, 'weight_coefficient': 0.6,
     'equipment_type': 'тренажер', 'description': None, 'video_file_id': None},
    {'name': 'Румынская тяга', 'muscle_group': 'ноги', 'is_base': False, 'weight_coefficient': 0.7,
     'equipment_type': 'штанга', 'description': None, 'video_file_id': None},
    {'name': 'Выпады', 'muscle_group': 'ноги', 'is_base': False, 'weight_coefficient': 0.5, 'equipment_type': 'гантели',
     'description': None, 'video_file_id': None},

    # Спина
    {'name': 'Тяга верхнего блока', 'muscle_group': 'спина', 'is_base': False, 'weight_coefficient': 0.6,
     'equipment_type': 'тренажер', 'description': None, 'video_file_id': None},
    {'name': 'Тяга нижнего блока', 'muscle_group': 'спина', 'is_base': False, 'weight_coefficient': 0.65,
     'equipment_type': 'тренажер', 'description': None, 'video_file_id': None},
    {'name': 'Тяга гантели в наклоне', 'muscle_group': 'спина', 'is_base': False, 'weight_coefficient': 0.55,
     'equipment_type': 'гантели', 'description': None, 'video_file_id': None},
    {'name': 'Гиперэкстензия', 'muscle_group': 'спина', 'is_base': False, 'weight_coefficient': 0.3,
     'equipment_type': 'свой вес', 'description': None, 'video_file_id': None},

    # Бицепс
    {'name': 'Молотки', 'muscle_group': 'бицепс', 'is_base': False, 'weight_coefficient': 0.85,
     'equipment_type': 'гантели', 'description': None, 'video_file_id': None},
    {'name': 'Подъем на скамье Скотта', 'muscle_group': 'бицепс', 'is_base': False, 'weight_coefficient': 0.7,
     'equipment_type': 'штанга', 'description': None, 'video_file_id': None},
    {'name': 'Концентрированный подъем', 'muscle_group': 'бицепс', 'is_base': False, 'weight_coefficient': 0.6,
     'equipment_type': 'гантели', 'description': None, 'video_file_id': None},

    # Трицепс
    {'name': 'Французский жим', 'muscle_group': 'трицепс', 'is_base': False, 'weight_coefficient': 0.6,
     'equipment_type': 'штанга', 'description': None, 'video_file_id': None},
    {'name': 'Разгибания на блоке', 'muscle_group': 'трицепс', 'is_base': False, 'weight_coefficient': 0.5,
     'equipment_type': 'тренажер', 'description': None, 'video_file_id': None},
    {'name': 'Разгибания с гантелей', 'muscle_group': 'трицепс', 'is_base': False, 'weight_coefficient': 0.55,
     'equipment_type': 'гантели', 'description': None, 'video_file_id': None},

    # Пресс
    {'name': 'Скручивания', 'muscle_group': 'пресс', 'is_base': True, 'weight_coefficient': 1.0,
     'equipment_type': 'свой вес', 'description': None, 'video_file_id': None},
    {'name': 'Планка', 'muscle_group': 'пресс', 'is_base': True, 'weight_coefficient': 1.0,
     'equipment_type': 'свой вес', 'description': None, 'video_file_id': None},
    {'name': 'Подъем ног в висе', 'muscle_group': 'пресс', 'is_base': True, 'weight_coefficient': 1.0,
     'equipment_type': 'свой вес', 'description': None, 'video_file_id': None},
    {'name': 'Боковые скручивания', 'muscle_group': 'пресс', 'is_base': False, 'weight_coefficient': 1.0,
     'equipment_type': 'свой вес', 'description': None, 'video_file_id': None},
    {'name': 'Велосипед', 'muscle_group': 'пресс', 'is_base': False, 'weight_coefficient': 1.0,
     'equipment_type': 'свой вес', 'description': None, 'video_file_id': None},
]


def create_template_excel():
    """Создание шаблона Excel файла с упражнениями"""
    print(f"📄 Создание {TEMPLATE_FILE}...")

    # Создаем DataFrame
    df = pd.DataFrame(INITIAL_EXERCISES)

    # Добавляем пустую колонку remove
    df['remove'] = ''

    # Порядок колонок
    columns_order = ['name', 'muscle_group', 'is_base', 'weight_coefficient', 'equipment_type', 'description',
                     'video_file_id', 'remove']
    df = df[columns_order]

    # Сохраняем в Excel
    with pd.ExcelWriter(TEMPLATE_FILE, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Exercises')

    print(f"[{datetime.now().strftime('%d.%m.%Y %H:%M:%S')}] Создан файл {TEMPLATE_FILE}")


def import_from_excel(filepath=TEMPLATE_FILE):
    """Импорт упражнений из Excel в базу данных"""
    try:
        df = pd.read_excel(filepath)

        added = 0
        updated = 0
        deleted = 0

        for _, row in df.iterrows():
            # Проверка на удаление
            if pd.notna(row.get('remove')) and str(row.get('remove')).lower() == 'true':
                # Удаляем упражнение
                existing = models.get_exercise_by_name(row['name'])
                if existing:
                    # Проверяем, используется ли это упражнение у юзеров как базовое
                    users_with_exercise = models.get_users_with_base_exercise(existing['id'])
                    if users_with_exercise:
                        # Уведомим юзеров позже через хэндлер
                        pass
                    models.delete_exercise(existing['id'])
                    deleted += 1
                continue

            name = row['name']
            muscle_group = row['muscle_group']
            is_base = bool(row['is_base'])
            weight_coefficient = float(row['weight_coefficient'])
            description = row.get('description', None) if pd.notna(row.get('description')) else None
            video_file_id = row.get('video_file_id', None) if pd.notna(row.get('video_file_id')) else None
            equipment_type = row.get('equipment_type', 'штанга') if pd.notna(row.get('equipment_type')) else 'штанга'

            # Проверяем существование
            existing = models.get_exercise_by_name(name)

            if existing:
                # Обновляем
                models.update_exercise_by_name(
                    name,
                    muscle_group=muscle_group,
                    is_base=is_base,
                    weight_coefficient=weight_coefficient,
                    equipment_type=equipment_type,
                    description=description,
                    video_file_id=video_file_id
                )
                updated += 1
            else:
                # Добавляем новое
                models.add_exercise(
                    name=name,
                    muscle_group=muscle_group,
                    is_base=is_base,
                    weight_coefficient=weight_coefficient,
                    equipment_type=equipment_type,
                    description=description,
                    video_file_id=video_file_id
                )
                added += 1

        print(f"✅ Импорт завершен: добавлено {added}, обновлено {updated}, удалено {deleted}")
        return added, updated, deleted

    except Exception as e:
        print(f"❌ Ошибка импорта: {e}")
        return 0, 0, 0


def export_to_excel(filepath='exercises_export.xlsx'):
    """Экспорт всех упражнений из БД в Excel"""
    exercises = models.get_all_exercises()

    data = []
    for ex in exercises:
        data.append({
            'name': ex['name'],
            'muscle_group': ex['muscle_group'],
            'is_base': ex['is_base'],
            'weight_coefficient': ex['weight_coefficient'],
            'equipment_type': ex['equipment_type'],
            'description': ex['description'],
            'video_file_id': ex['video_file_id'],
            'remove': ''
        })

    df = pd.DataFrame(data)

    with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Exercises')

    print(f"[{datetime.now().strftime('%d.%m.%Y %H:%M:%S')}] Экспорт в {filepath} завершен")
    return filepath