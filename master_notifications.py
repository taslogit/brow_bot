"""
Система уведомлений для мастера
"""
from aiogram import Bot
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
from datetime import datetime
from models import MasterNotification, Appointment, User, Review, SystemSettings
from config import settings
from sqlalchemy import select
import logging

logger = logging.getLogger(__name__)


class MasterNotificationService:
    """Сервис уведомлений для мастера"""
    
    def __init__(self, bot: Bot):
        self.bot = bot
    
    async def get_master_telegram_id(self, session: AsyncSession) -> int:
        """Получить telegram_id мастера из БД или настроек"""
        try:
            result = await session.execute(
                select(SystemSettings).filter(SystemSettings.key == "master_telegram_id")
            )
            setting = result.scalar_one_or_none()
            if setting and setting.value:
                return int(setting.value)
        except Exception as e:
            logger.error(f"Error getting master telegram_id from DB: {e}")
        
        # Возвращаем из настроек по умолчанию
        return settings.MASTER_TELEGRAM_ID
    
    async def send_notification_to_master(
        self,
        session: AsyncSession,
        notification_type: str,
        title: str,
        message: str,
        related_id: Optional[int] = None,
        related_type: Optional[str] = None
    ):
        """Отправка уведомления мастеру"""
        try:
            # Сохраняем уведомление в БД
            notification = MasterNotification(
                notification_type=notification_type,
                title=title,
                message=message,
                related_id=related_id,
                related_type=related_type
            )
            session.add(notification)
            await session.commit()
            
            # Получаем актуальный ID мастера
            master_id = await self.get_master_telegram_id(session)
            
            # Отправляем в Telegram
            text = f"🔔 <b>{title}</b>\n\n{message}"
            await self.bot.send_message(
                chat_id=master_id,
                text=text,
                parse_mode="HTML"
            )
            
            logger.info(f"Notification sent to master: {notification_type}")
        except Exception as e:
            logger.error(f"Error sending notification to master: {e}")
    
    async def notify_new_appointment(
        self,
        session: AsyncSession,
        appointment: Appointment
    ):
        """Уведомление о новой записи"""
        if not settings.NOTIFY_ON_NEW_APPOINTMENT:
            return
        
        user = appointment.user
        service = appointment.service
        date_str = appointment.appointment_date.strftime("%d.%m.%Y в %H:%M")
        
        title = "💕 Моя любимая, у тебя новая запись!"
        message = f"""
💖 <b>Дорогая,</b>

У тебя новая запись на работу! Ты справишься, как всегда! 💪✨

👤 <b>Клиент:</b> {user.first_name or 'Не указано'}
📱 @{user.username or 'не указан'}
💅 <b>Услуга:</b> {service.name}
📅 <b>Дата:</b> {date_str}
⏱ <b>Длительность:</b> {service.duration_minutes} минут
💰 <b>Цена:</b> {appointment.final_price}₽

Я так горжусь тобой! Ты лучшая! 🌟
ID записи: #{appointment.id}
"""
        
        await self.send_notification_to_master(
            session=session,
            notification_type="new_appointment",
            title=title,
            message=message,
            related_id=appointment.id,
            related_type="appointment"
        )
    
    async def notify_cancellation(
        self,
        session: AsyncSession,
        appointment: Appointment
    ):
        """Уведомление об отмене записи"""
        if not settings.NOTIFY_ON_CANCELLATION:
            return
        
        user = appointment.user
        date_str = appointment.appointment_date.strftime("%d.%m.%Y в %H:%M")
        
        title = "💔 Дорогая, запись отменена"
        message = f"""
💖 <b>Моя любимая,</b>

К сожалению, запись была отменена. Но это не страшно - у тебя будет больше времени для отдыха! 😊

👤 <b>Клиент:</b> {user.first_name or 'Не указано'}
📱 @{user.username or 'не указан'}
📅 <b>Была записана на:</b> {date_str}
💅 <b>Услуга:</b> {appointment.service.name}

Не расстраивайся, всё будет хорошо! Я всегда рядом! 💕
ID записи: #{appointment.id}
"""
        
        await self.send_notification_to_master(
            session=session,
            notification_type="cancellation",
            title=title,
            message=message,
            related_id=appointment.id,
            related_type="appointment"
        )
    
    async def notify_new_review(
        self,
        session: AsyncSession,
        review: Review
    ):
        """Уведомление о новом отзыве"""
        if not settings.NOTIFY_ON_REVIEW:
            return
        
        user = review.user
        stars = "⭐" * review.rating
        
        title = f"💕 Моя звездочка, тебе новый отзыв! {stars}"
        message = f"""
💖 <b>Дорогая,</b>

Кто-то оставил отзыв о твоей работе! Ты делаешь людей красивее и счастливее! ✨

👤 <b>Клиент:</b> {user.first_name or 'Не указано'}
📱 @{user.username or 'не указан'}
⭐ <b>Оценка:</b> {review.rating}/5
"""
        
        if review.text:
            message += f"\n💬 <b>Отзыв:</b>\n{review.text}\n"
        
        message += f"\nТы просто невероятная! Я так тобой горжусь! 🌟💕\nID отзыва: #{review.id}"
        
        await self.send_notification_to_master(
            session=session,
            notification_type="review",
            title=title,
            message=message,
            related_id=review.id,
            related_type="review"
        )
    
    async def notify_appointment_reminder(
        self,
        session: AsyncSession,
        appointment: Appointment,
        hours_before: int
    ):
        """Напоминание о предстоящей записи"""
        user = appointment.user
        service = appointment.service
        date_str = appointment.appointment_date.strftime("%d.%m.%Y в %H:%M")
        
        if hours_before == 24:
            title = "💕 Дорогая, напоминаю о завтрашней записи"
            time_text = "завтра"
        else:
            title = f"💖 Моя любимая, запись через {hours_before} часа!"
            time_text = f"через {hours_before} часа"
        
        message = f"""
💖 <b>Моя красавица,</b>

Напоминаю, что у тебя запись {time_text}! Не забудь подготовиться! 💪✨

👤 <b>Клиент:</b> {user.first_name or 'Не указано'}
📱 @{user.username or 'не указан'}
💅 <b>Услуга:</b> {service.name}
📅 <b>Время:</b> {date_str}
⏱ <b>Длительность:</b> {service.duration_minutes} минут

Ты справишься, как всегда! Я в тебя верю! 🌟💕
ID записи: #{appointment.id}
"""
        
        await self.send_notification_to_master(
            session=session,
            notification_type="reminder",
            title=title,
            message=message,
            related_id=appointment.id,
            related_type="appointment"
        )
    
    async def get_unread_notifications(
        self,
        session: AsyncSession,
        limit: int = 10
    ) -> list[MasterNotification]:
        """Получение непрочитанных уведомлений"""
        result = await session.execute(
            select(MasterNotification)
            .filter(MasterNotification.read == False)
            .order_by(MasterNotification.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
    
    async def mark_notification_read(
        self,
        session: AsyncSession,
        notification_id: int
    ):
        """Отметить уведомление как прочитанное"""
        notification = await session.get(MasterNotification, notification_id)
        if notification:
            notification.read = True
            notification.read_at = datetime.now()
            await session.commit()



