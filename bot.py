"""
Основной файл Telegram бота
"""
import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.enums import ParseMode

from config import settings
from database import init_db, get_db
from handlers import (
    common, appointments, services, reviews, referral, profile, master, faq, admin
)
from master_tips import MasterTipsService
from master_notifications import MasterNotificationService
from scheduler import setup_scheduler
from middleware import DatabaseMiddleware

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def on_startup(bot: Bot):
    """Действия при запуске бота"""
    logger.info("Bot starting up...")
    
    # Инициализация БД
    await init_db()
    
    # Инициализация подсказок
    async for session in get_db():
        tips_service = MasterTipsService()
        await tips_service.initialize_default_tips(session)
        break
    
    # Настройка планировщика для напоминаний
    await setup_scheduler(bot)
    
    # Отправляем уведомление мастеру
    try:
        await bot.send_message(
            chat_id=settings.MASTER_TELEGRAM_ID,
            text=(
                "💕 <b>Моя любимая!</b>\n\n"
                "Твой бот запущен и готов к работе! ✨\n\n"
                "Я всегда рядом, чтобы поддерживать тебя! 💖\n"
                "Ты справишься со всем! Я в тебя верю! 🌟"
            ),
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Error sending startup message to master: {e}")
    
    logger.info("Bot started successfully!")


async def on_shutdown(bot: Bot):
    """Действия при остановке бота"""
    logger.info("Bot shutting down...")
    try:
        # Получаем актуальный ID мастера из БД
        from handlers.admin import get_master_telegram_id
        from database import AsyncSessionLocal
        
        async with AsyncSessionLocal() as session:
            master_id = await get_master_telegram_id(session)
            await bot.send_message(
                chat_id=master_id,
                text=(
                    "💔 <b>Дорогая,</b>\n\n"
                    "Бот временно остановлен.\n\n"
                    "Не переживай, всё будет хорошо! 💕\n"
                    "Я всегда с тобой! 💖"
                ),
                parse_mode="HTML"
            )
    except:
        pass
    logger.info("Bot stopped")


async def main():
    """Главная функция"""
    # Создаем бота и диспетчер
    bot = Bot(
        token=settings.BOT_TOKEN,
        parse_mode=ParseMode.HTML
    )
    dp = Dispatcher(storage=MemoryStorage())
    
    # Регистрируем middleware для БД
    dp.message.middleware(DatabaseMiddleware())
    dp.callback_query.middleware(DatabaseMiddleware())
    
    # Регистрируем роутеры (FAQ должен быть последним, чтобы не перехватывать другие команды)
    dp.include_router(common.router)
    dp.include_router(admin.router)  # Админские команды
    dp.include_router(appointments.router)
    dp.include_router(services.router)
    dp.include_router(reviews.router)
    dp.include_router(referral.router)
    dp.include_router(profile.router)
    dp.include_router(master.router)
    dp.include_router(faq.router)  # FAQ в конце для обработки общих вопросов
    
    # Регистрируем обработчики запуска и остановки
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)
    
    # Запускаем бота
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()


async def start_reminder_worker():
    """Запустить фоновую задачу для напоминаний"""
    from reminders import reminder_worker
    asyncio.create_task(reminder_worker())


if __name__ == "__main__":
    asyncio.run(main())



