from aiogram import Bot
from database import models
from datetime import datetime, timedelta
import pytz
import config
import asyncio


async def check_and_send_reminders(bot: Bot):
    """Проверить и отправить напоминания о тренировках"""

    # Получаем текущее время в московском часовом поясе
    tz = pytz.timezone(config.TIMEZONE)
    now = datetime.now(tz)

    # Проверяем что сейчас 10:00
    if now.hour != config.REMINDER_TIME:
        return

    print(f"[{now.strftime('%d.%m.%Y %H:%M:%S')}] Проверка напоминаний...")

    # Получаем всех пользователей (нужно добавить функцию)
    conn = models.get_connection()
    users = conn.execute("SELECT * FROM users").fetchall()
    conn.close()

    for user in users:
        try:
            # Получаем последнюю тренировку
            last_workout = models.get_last_workout(user['id'])

            if not last_workout:
                # Нет тренировок - пропускаем
                continue

            # Вычисляем дни с последней тренировки
            last_date = datetime.strptime(last_workout['date'], '%Y-%m-%d')
            days_since = (now.date() - last_date.date()).days

            # Определяем интервал в зависимости от режима
            if user['training_mode'] == 'сплит':
                # Сплит: каждые 2-3 дня
                min_interval = 2
                max_interval = 3
            else:
                # Фулбади: каждые 3-4 дня
                min_interval = 3
                max_interval = 4

            # Отправляем напоминание если прошло достаточно времени
            if min_interval <= days_since <= max_interval:
                await bot.send_message(
                    user['tg_id'],
                    f"Пора на тренировку! 💪\n\n"
                    f"С последней тренировки прошло {days_since} дней.\n"
                    f"Не забывай про свои цели! 🔥"
                )
                print(f"[{now.strftime('%d.%m.%Y %H:%M:%S')}] Напоминание отправлено пользователю {user['tg_id']}")

        except Exception as e:
            print(
                f"[{now.strftime('%d.%m.%Y %H:%M:%S')}] Ошибка отправки напоминания пользователю {user['tg_id']}: {e}")


async def reminder_scheduler(bot: Bot):
    """Планировщик напоминаний (запускается каждый час)"""
    while True:
        try:
            await check_and_send_reminders(bot)
        except Exception as e:
            print(f"Ошибка в планировщике напоминаний: {e}")

        # Ждем 1 час
        await asyncio.sleep(3600)