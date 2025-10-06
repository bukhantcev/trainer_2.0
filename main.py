import asyncio
import os
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from database import db
from database import models
from services.excel_handler import create_template_excel, import_from_excel
import config

# Импортируем роутеры
from handlers import start, profile, workout, history, admin, reminders


async def on_startup(bot: Bot):
    """Действия при запуске бота"""
    print("=" * 50)
    print("🤖 Запуск бота для планирования тренировок")
    print("=" * 50)

    # Проверяем наличие БД
    db_exists = os.path.exists(config.DATABASE_PATH)

    # Инициализируем БД
    db.init_db()

    # Если БД только что создана - заполняем из шаблона
    if not db_exists:
        print("📝 Создание справочника упражнений...")

        # Проверяем наличие шаблона
        if not os.path.exists('exercises_template.xlsx'):
            print("📄 Создание exercises_template.xlsx...")
            create_template_excel()

        # Импортируем упражнения
        print("📥 Импорт упражнений в БД...")
        try:
            for result in import_from_excel('exercises_template.xlsx'):
                if result[0] == 'stats':
                    _, added, updated, deleted, _ = result
                    print(f"✅ Импорт завершен: добавлено {added}, обновлено {updated}, удалено {deleted}")
        except Exception as e:
            print(f"❌ Ошибка импорта: {e}")

    print("✅ Бот готов к работе!")
    print(f"📊 База данных: {config.DATABASE_PATH}")
    print(f"👥 Администраторы: {config.ADMIN_IDS}")
    print("=" * 50)

    # Запускаем планировщик напоминаний
    asyncio.create_task(reminders.reminder_scheduler(bot))


async def main():
    """Главная функция"""

    # Проверяем наличие токена
    if not config.BOT_TOKEN:
        print("❌ Ошибка: BOT_TOKEN не установлен в .env файле!")
        return

    # Создаем бота и диспетчер
    bot = Bot(token=config.BOT_TOKEN)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    # Регистрируем роутеры
    dp.include_router(start.router)
    dp.include_router(profile.router)
    dp.include_router(workout.router)
    dp.include_router(history.router)
    dp.include_router(admin.router)

    # Регистрируем startup
    dp.startup.register(on_startup)

    # Запускаем бота
    try:
        await on_startup(bot)
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except KeyboardInterrupt:
        print("\n⛔ Остановка бота...")
    finally:
        await bot.session.close()
        print("👋 Бот остановлен")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("\n👋 Завершение работы")