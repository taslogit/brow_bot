"""
Конфигурация для бота бровиста
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Telegram Bot
    BOT_TOKEN: str
    MASTER_TELEGRAM_ID: int  # ID мастера в Telegram для уведомлений
    
    # База данных
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/brow_bot"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Настройки бота
    BOT_USERNAME: Optional[str] = None
    WEBAPP_URL: Optional[str] = None  # URL для Telegram Mini App
    
    # Настройки записи
    WORK_START_HOUR: int = 9  # Начало рабочего дня
    WORK_END_HOUR: int = 20   # Конец рабочего дня
    APPOINTMENT_DURATION_MINUTES: int = 60  # Длительность сеанса по умолчанию
    REMINDER_HOURS_BEFORE: list[int] = [24, 2]  # Напоминания за 24ч и 2ч
    
    # Реферальная система
    REFERRAL_DISCOUNT_PERCENT: int = 10  # Скидка за реферала
    REVIEW_DISCOUNT_PERCENT: int = 10    # Скидка за отзыв
    
    # Настройки уведомлений
    NOTIFY_ON_NEW_APPOINTMENT: bool = True
    NOTIFY_ON_CANCELLATION: bool = True
    NOTIFY_ON_REVIEW: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()



