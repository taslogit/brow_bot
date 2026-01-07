"""
Хендлеры для услуг
"""
from aiogram import Router, F
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from models import Service
import logging

logger = logging.getLogger(__name__)

router = Router()


@router.message(F.text == "💅 Услуги и цены")
async def show_services(message: Message, session: AsyncSession):
    """Показать услуги и цены"""
    try:
        result = await session.execute(
            select(Service).filter(Service.is_active == True).order_by(Service.price)
        )
        services = list(result.scalars().all())
        
        if not services:
            await message.answer("К сожалению, услуги временно недоступны.")
            return
        
        text = """
━━━━━━━━━━━━━━━━━━━━
💅 <b>НАШИ УСЛУГИ</b>
━━━━━━━━━━━━━━━━━━━━

"""
        
        for idx, service in enumerate(services, 1):
            text += f"""
<b>✨ {service.name}</b>
━━━━━━━━━━━━━━━━━━━━
💰 <b>Цена:</b> {service.price}₽
⏱ <b>Длительность:</b> {service.duration_minutes} минут
"""
            if service.description:
                text += f"📝 <b>Описание:</b> {service.description}\n"
            text += "\n"
        
        text += """
━━━━━━━━━━━━━━━━━━━━
📅 <b>Для записи нажмите "Записаться на прием" в меню</b>
━━━━━━━━━━━━━━━━━━━━
"""
        
        await message.answer(text, parse_mode="HTML")
    except Exception as e:
        logger.error(f"Error in show_services: {e}")
        await message.answer("Произошла ошибка. Попробуйте позже.")



