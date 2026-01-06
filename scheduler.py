"""
Планировщик для напоминаний и автоматических задач
"""
import asyncio
from datetime import datetime, timedelta
from aiogram import Bot
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from models import Appointment, AppointmentStatus
from master_notifications import MasterNotificationService
from config import settings
from database import AsyncSessionLocal
import logging

logger = logging.getLogger(__name__)


async def check_appointment_reminders(bot: Bot):
    """Проверка и отправка напоминаний о записях"""
    try:
        async with AsyncSessionLocal() as session:
            now = datetime.now()
            
            # Напоминание за 24 часа
            reminder_24h_time = now + timedelta(hours=24)
            reminder_24h_start = reminder_24h_time - timedelta(minutes=30)
            reminder_24h_end = reminder_24h_time + timedelta(minutes=30)
            
            appointments_24h = await session.execute(
                select(Appointment).filter(
                    and_(
                        Appointment.appointment_date >= reminder_24h_start,
                        Appointment.appointment_date <= reminder_24h_end,
                        Appointment.status.in_([AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED]),
                        Appointment.reminder_sent_24h == False
                    )
                )
            )
            
            notification_service = MasterNotificationService(bot)
            
            for appointment in appointments_24h.scalars().all():
                try:
                    # Отправляем клиенту
                    await bot.send_message(
                        chat_id=appointment.user.telegram_id,
                        text=(
                            f"⏰ <b>Напоминание</b>\n\n"
                            f"У вас запись завтра в {appointment.appointment_date.strftime('%H:%M')}\n"
                            f"💅 Услуга: {appointment.service.name}\n"
                            f"⏱ Длительность: {appointment.service.duration_minutes} минут\n\n"
                            f"До встречи! 👋"
                        ),
                        parse_mode="HTML"
                    )
                    
                    # Отмечаем, что напоминание отправлено
                    appointment.reminder_sent_24h = True
                    
                    # Уведомляем мастера (с романтичным текстом)
                    await notification_service.notify_appointment_reminder(
                        session, appointment, 24
                    )
                except Exception as e:
                    logger.error(f"Error sending 24h reminder: {e}")
            
            # Напоминание за 2 часа
            reminder_2h_time = now + timedelta(hours=2)
            reminder_2h_start = reminder_2h_time - timedelta(minutes=30)
            reminder_2h_end = reminder_2h_time + timedelta(minutes=30)
            
            appointments_2h = await session.execute(
                select(Appointment).filter(
                    and_(
                        Appointment.appointment_date >= reminder_2h_start,
                        Appointment.appointment_date <= reminder_2h_end,
                        Appointment.status.in_([AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED]),
                        Appointment.reminder_sent_2h == False
                    )
                )
            )
            
            for appointment in appointments_2h.scalars().all():
                try:
                    # Отправляем клиенту
                    await bot.send_message(
                        chat_id=appointment.user.telegram_id,
                        text=(
                            f"⏰ <b>Напоминание</b>\n\n"
                            f"У вас запись через 2 часа в {appointment.appointment_date.strftime('%H:%M')}\n"
                            f"💅 Услуга: {appointment.service.name}\n\n"
                            f"Не забудьте! 👋"
                        ),
                        parse_mode="HTML"
                    )
                    
                    # Отмечаем, что напоминание отправлено
                    appointment.reminder_sent_2h = True
                    
                    # Уведомляем мастера (с романтичным текстом)
                    await notification_service.notify_appointment_reminder(
                        session, appointment, 2
                    )
                except Exception as e:
                    logger.error(f"Error sending 2h reminder: {e}")
            
            await session.commit()
    except Exception as e:
        logger.error(f"Error in check_appointment_reminders: {e}")


async def scheduler_loop(bot: Bot):
    """Основной цикл планировщика"""
    while True:
        try:
            await check_appointment_reminders(bot)
        except Exception as e:
            logger.error(f"Error in scheduler loop: {e}")
        
        # Проверяем каждые 30 минут
        await asyncio.sleep(1800)


async def setup_scheduler(bot: Bot):
    """Настройка планировщика"""
    # Запускаем планировщик в фоне
    asyncio.create_task(scheduler_loop(bot))
    logger.info("Scheduler started")



