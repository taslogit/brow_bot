"""
Общие хендлеры
"""
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command, CommandStart
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from keyboards import get_main_menu_keyboard
from models import User, Discount
from utils import generate_referral_code
from config import settings
import logging

logger = logging.getLogger(__name__)

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, session: AsyncSession):
    """Обработка команды /start"""
    try:
        # Обработка реферального кода
        referral_code = None
        if message.text and len(message.text.split()) > 1:
            referral_code = message.text.split()[1]
        
        # Проверяем, есть ли пользователь в БД
        result = await session.execute(
            select(User).filter(User.telegram_id == message.from_user.id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            # Создаем нового пользователя
            new_referral_code = generate_referral_code()
            # Проверяем уникальность
            while True:
                existing = await session.execute(
                    select(User).filter(User.referral_code == new_referral_code)
                )
                if existing.scalar_one_or_none() is None:
                    break
                new_referral_code = generate_referral_code()
            
            user = User(
                telegram_id=message.from_user.id,
                username=message.from_user.username,
                first_name=message.from_user.first_name,
                last_name=message.from_user.last_name,
                referral_code=new_referral_code
            )
            session.add(user)
            await session.flush()
            
            # Обрабатываем реферальный код, если есть
            if referral_code and not user.referred_by_id:
                referrer_result = await session.execute(
                    select(User).filter(User.referral_code == referral_code)
                )
                referrer = referrer_result.scalar_one_or_none()
                
                if referrer and referrer.id != user.id:
                    user.referred_by_id = referrer.id
                    
                    # Создаем скидки для обоих
                    referrer_discount = Discount(
                        user_id=referrer.id,
                        percent=settings.REFERRAL_DISCOUNT_PERCENT,
                        source="referral",
                        source_id=user.id
                    )
                    session.add(referrer_discount)
                    
                    new_client_discount = Discount(
                        user_id=user.id,
                        percent=settings.REFERRAL_DISCOUNT_PERCENT,
                        source="referral",
                        source_id=referrer.id
                    )
                    session.add(new_client_discount)
                    
                    referrer.referral_points += 1
                    
                    # Уведомляем реферера (будет отправлено после commit)
                    try:
                        await message.bot.send_message(
                            chat_id=referrer.telegram_id,
                            text=f"🎉 У вас новый реферал! Вы получили скидку {settings.REFERRAL_DISCOUNT_PERCENT}% на следующий визит!"
                        )
                    except:
                        pass
            
            await session.commit()
            
            welcome_text = f"""
✨ <b>Добро пожаловать, {message.from_user.first_name}!</b> ✨

━━━━━━━━━━━━━━━━━━━━
🎀 <b>Я помогу вам записаться на прием к мастеру по бровям</b> 🎀
━━━━━━━━━━━━━━━━━━━━

<b>✨ Что я умею:</b>

📅 <b>Запись на прием</b>
   Быстро и удобно выберите дату и время

💅 <b>Просмотр услуг и цен</b>
   Полный каталог с описанием

⭐ <b>Отзывы и рейтинг</b>
   Читайте отзывы других клиентов

🎁 <b>Реферальная программа</b>
   Пригласи друга — получи скидку!

📋 <b>Управление записями</b>
   Просмотр и отмена ваших записей

━━━━━━━━━━━━━━━━━━━━
💖 <b>Начнем? Выберите действие в меню ниже 👇</b>
"""
            if referral_code:
                welcome_text += f"\n\n🎁 <b>Бонус!</b> Вы зарегистрировались по реферальной ссылке!\n💝 Вы получили скидку <b>{settings.REFERRAL_DISCOUNT_PERCENT}%</b> на первый визит!"
        else:
            welcome_text = f"""
✨ <b>С возвращением, {user.first_name or message.from_user.first_name}!</b> ✨

━━━━━━━━━━━━━━━━━━━━
💖 <b>Чем могу помочь?</b>
━━━━━━━━━━━━━━━━━━━━

Выберите действие в меню ниже 👇
"""
        
        webapp_url = getattr(settings, 'WEBAPP_URL', None)
        await message.answer(
            welcome_text,
            reply_markup=get_main_menu_keyboard(web_app_url=webapp_url),
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Error in cmd_start: {e}")
        await message.answer("Произошла ошибка. Попробуйте позже.")


@router.message(Command("help"))
@router.message(F.text == "❓ Помощь")
async def cmd_help(message: Message):
    """Помощь"""
    help_text = """
━━━━━━━━━━━━━━━━━━━━
❓ <b>ПОМОЩЬ</b>
━━━━━━━━━━━━━━━━━━━━

<b>📋 Основные команды:</b>
/start — Начать работу с ботом
/help — Показать эту справку

━━━━━━━━━━━━━━━━━━━━
<b>📅 Как записаться:</b>
━━━━━━━━━━━━━━━━━━━━

1️⃣ Нажмите "📅 Записаться на прием"
2️⃣ Выберите услугу из списка
3️⃣ Выберите удобную дату и время
4️⃣ Подтвердите запись

━━━━━━━━━━━━━━━━━━━━
<b>🎁 Реферальная программа:</b>
━━━━━━━━━━━━━━━━━━━━

Пригласите друга по вашей реферальной ссылке, и вы оба получите скидку!

━━━━━━━━━━━━━━━━━━━━
<b>⭐ Отзывы:</b>
━━━━━━━━━━━━━━━━━━━━

После визита оставьте отзыв и получите скидку 10% на следующий сеанс!

━━━━━━━━━━━━━━━━━━━━
<b>💬 Вопросы?</b>
━━━━━━━━━━━━━━━━━━━━

Напишите мастеру через бота или свяжитесь напрямую.
"""
    await message.answer(help_text, parse_mode="HTML")


@router.message(F.text == "◀️ Главное меню")
async def back_to_main(message: Message):
    """Возврат в главное меню"""
    webapp_url = getattr(settings, 'WEBAPP_URL', None)
    await message.answer(
        "Главное меню:",
        reply_markup=get_main_menu_keyboard(web_app_url=webapp_url)
    )

