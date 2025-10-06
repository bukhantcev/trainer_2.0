import os
from dotenv import load_dotenv

load_dotenv()

# Основные настройки
BOT_TOKEN = os.getenv('BOT_TOKEN')
DATABASE_PATH = os.getenv('DATABASE_PATH', 'bot_database.db')
ADMIN_IDS = [int(x.strip()) for x in os.getenv('ADMIN_IDS', '').split(',') if x.strip()]

# Часовой пояс
TIMEZONE = 'Europe/Moscow'

# Время напоминаний
REMINDER_TIME = 10  # 10:00

# Диапазоны повторений
REPS_RANGES = {
    'сила': {
        'новичок': (int(os.getenv('STRENGTH_BEGINNER_MIN', 8)), int(os.getenv('STRENGTH_BEGINNER_MAX', 10))),
        'средний': (int(os.getenv('STRENGTH_INTERMEDIATE_MIN', 6)), int(os.getenv('STRENGTH_INTERMEDIATE_MAX', 8))),
        'продвинутый': (int(os.getenv('STRENGTH_ADVANCED_MIN', 4)), int(os.getenv('STRENGTH_ADVANCED_MAX', 6))),
    },
    'масса': {
        'новичок': (int(os.getenv('MASS_BEGINNER_MIN', 10)), int(os.getenv('MASS_BEGINNER_MAX', 14))),
        'средний': (int(os.getenv('MASS_INTERMEDIATE_MIN', 8)), int(os.getenv('MASS_INTERMEDIATE_MAX', 12))),
        'продвинутый': (int(os.getenv('MASS_ADVANCED_MIN', 6)), int(os.getenv('MASS_ADVANCED_MAX', 10))),
    },
    'похудение': {
        'новичок': (int(os.getenv('CUTTING_BEGINNER_MIN', 12)), int(os.getenv('CUTTING_BEGINNER_MAX', 16))),
        'средний': (int(os.getenv('CUTTING_INTERMEDIATE_MIN', 10)), int(os.getenv('CUTTING_INTERMEDIATE_MAX', 14))),
        'продвинутый': (int(os.getenv('CUTTING_ADVANCED_MIN', 8)), int(os.getenv('CUTTING_ADVANCED_MAX', 12))),
    }
}

# Количество подходов в неделю по уровню
WEEKLY_SETS = {
    'новичок': 4,
    'средний': 6,
    'продвинутый': 10
}

# Рекомендуемый отдых между подходами (в минутах)
REST_TIME = {
    'сила': '2-3 минуты',
    'масса': '1-2 минуты',
    'похудение': '30-60 секунд'
}

# Группы мышц
MUSCLE_GROUPS = ['грудь', 'плечи', 'ноги', 'спина', 'бицепс', 'трицепс', 'пресс']

# Пары для сплита
SPLIT_PAIRS = [
    ('грудь', 'трицепс'),
    ('ноги', 'плечи'),
    ('спина', 'бицепс')
]