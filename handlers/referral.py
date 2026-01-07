"""
Хендлеры для реферальной системы
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from models import User, Discount
from keyboards import get_referral_keyboard, get_main_menu_keyboard
from config import settings
import logging

logger = logging.getLogger(__name__)

router = Router()


@router.message(F.text == "🎁 Реферальная программа")
async def show_referral_info(message: Message, session: AsyncSession):
    """Информация о реферальной программе"""
    try:
        user_result = await session.execute(
            select(User).filter(User.telegram_id == message.from_user.id)
        )
        user = user_result.scalar_one_or_none()
        
        if not user:
            await message.answer("Пользователь не найден. Используйте /start")
            return
        
        # Подсчитываем количество рефералов
        referrals_count = await session.execute(
            select(func.count(User.id))
            .filter(User.referred_by_id == user.id)
        )
        count = referrals_count.scalar() or 0
        
        referral_link = f"https://t.me/{message.bot.username}?start={user.referral_code}"
        
        text = f"""
━━━━━━━━━━━━━━━━━━━━
🎁 <b>РЕФЕРАЛЬНАЯ ПРОГРАММА</b>
━━━━━━━━━━━━━━━━━━━━

👥 <b>Ваши рефералы:</b>
   {count} человек

━━━━━━━━━━━━━━━━━━━━
💰 <b>КАК ЭТО РАБОТАЕТ:</b>
━━━━━━━━━━━━━━━━━━━━

1️⃣ Поделитесь своей реферальной ссылкой с друзьями

2️⃣ Когда друг запишется по вашей ссылке, вы оба получите скидку <b>{settings.REFERRAL_DISCOUNT_PERCENT}%</b>!

3️⃣ Скидка действует на следующий визит

━━━━━━━━━━━━━━━━━━━━
🔗 <b>ВАША РЕФЕРАЛЬНАЯ ССЫЛКА:</b>
━━━━━━━━━━━━━━━━━━━━

<code>{referral_link}</code>

━━━━━━━━━━━━━━━━━━━━
📋 Нажмите кнопку ниже, чтобы скопировать ссылку!
━━━━━━━━━━━━━━━━━━━━
"""
        
        await message.answer(
            text,
            reply_markup=get_referral_keyboard(user.id, user.referral_code),
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Error in show_referral_info: {e}")
        await message.answer("Произошла ошибка. Попробуйте позже.")


@router.callback_query(F.data.startswith("copy_referral_"))
async def copy_referral_link(callback: CallbackQuery):
    """Копирование реферальной ссылки"""
    referral_code = callback.data.split("_", 2)[2]
    referral_link = f"https://t.me/{callback.bot.username}?start={referral_code}"
    
    await callback.answer(
        f"Ссылка скопирована!\n\n{referral_link}",
        show_alert=True
    )


@router.callback_query(F.data.startswith("my_referrals_"))
async def show_my_referrals(callback: CallbackQuery, session: AsyncSession):
    """Показать рефералов пользователя"""
    try:
        user_id = int(callback.data.split("_")[2])
        
        result = await session.execute(
            select(User).filter(User.referred_by_id == user_id)
        )
        referrals = list(result.scalars().all())
        
        if not referrals:
            await callback.answer("У вас пока нет рефералов", show_alert=True)
            return
        
        text = f"👥 <b>Ваши рефералы ({len(referrals)}):</b>\n\n"
        
        for ref in referrals:
            name = ref.first_name or "Не указано"
            text += f"👤 {name}\n"
            if ref.username:
                text += f"   @{ref.username}\n"
            text += "\n"
        
        await callback.message.edit_text(text, parse_mode="HTML")
        await callback.answer()
    except Exception as e:
        logger.error(f"Error in show_my_referrals: {e}")
        await callback.answer("Ошибка загрузки рефералов", show_alert=True)



