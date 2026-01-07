"""
Хендлеры для профиля
"""
from aiogram import Router, F
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from models import User, Appointment, Discount
from utils import format_user_info
import logging

logger = logging.getLogger(__name__)

router = Router()


@router.message(F.text == "👤 Профиль")
async def show_profile(message: Message, session: AsyncSession):
    """Показать профиль пользователя"""
    try:
        user_result = await session.execute(
            select(User).filter(User.telegram_id == message.from_user.id)
        )
        user = user_result.scalar_one_or_none()
        
        if not user:
            await message.answer("Пользователь не найден. Используйте /start")
            return
        
        # Статистика пользователя
        appointments_count = await session.execute(
            select(func.count(Appointment.id))
            .filter(Appointment.user_id == user.id)
        )
        apt_count = appointments_count.scalar() or 0
        
        completed_count = await session.execute(
            select(func.count(Appointment.id))
            .filter(
                Appointment.user_id == user.id,
                Appointment.status == "completed"
            )
        )
        completed = completed_count.scalar() or 0
        
        # Доступные скидки
        discounts_count = await session.execute(
            select(func.count(Discount.id))
            .filter(
                Discount.user_id == user.id,
                Discount.used == False
            )
        )
        discounts = discounts_count.scalar() or 0
        
        text = f"""
━━━━━━━━━━━━━━━━━━━━
👤 <b>ВАШ ПРОФИЛЬ</b>
━━━━━━━━━━━━━━━━━━━━

{format_user_info(user)}

━━━━━━━━━━━━━━━━━━━━
📊 <b>СТАТИСТИКА</b>
━━━━━━━━━━━━━━━━━━━━

📅 <b>Всего записей:</b>
   {apt_count}

✅ <b>Завершено:</b>
   {completed}

🎁 <b>Доступных скидок:</b>
   {discounts}
"""
        
        await message.answer(text, parse_mode="HTML")
    except Exception as e:
        logger.error(f"Error in show_profile: {e}")
        await message.answer("Произошла ошибка. Попробуйте позже.")



