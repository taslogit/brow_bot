"""
Хендлеры для отзывов
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime

from models import User, Appointment, Review, ReviewStatus, Discount
from keyboards import get_review_rating_keyboard, get_appointment_actions_keyboard
from master_notifications import MasterNotificationService
from config import settings
import logging

logger = logging.getLogger(__name__)

router = Router()


class ReviewStates(StatesGroup):
    """Состояния для отзыва"""
    rating = State()
    text = State()


@router.message(F.text == "⭐ Отзывы")
async def show_reviews(message: Message, session: AsyncSession):
    """Показать отзывы"""
    try:
        # Получаем одобренные отзывы
        result = await session.execute(
            select(Review)
            .filter(Review.status == ReviewStatus.APPROVED)
            .order_by(Review.created_at.desc())
            .limit(10)
        )
        reviews = list(result.scalars().all())
        
        if not reviews:
            await message.answer(
                "Пока нет отзывов.\n\n"
                "Будьте первым, кто оставит отзыв после визита! ⭐"
            )
            return
        
        # Подсчитываем средний рейтинг
        avg_result = await session.execute(
            select(func.avg(Review.rating))
            .filter(Review.status == ReviewStatus.APPROVED)
        )
        avg_rating = avg_result.scalar() or 0
        
        text = f"⭐ <b>Отзывы клиентов</b>\n\n"
        text += f"📊 <b>Средний рейтинг:</b> {avg_rating:.1f}/5.0\n\n"
        
        for review in reviews:
            stars = "⭐" * review.rating
            user_name = review.user.first_name or "Аноним"
            date_str = review.created_at.strftime("%d.%m.%Y")
            
            text += f"{stars} <b>{user_name}</b> ({date_str})\n"
            if review.text:
                text += f"{review.text}\n"
            text += "\n"
        
        await message.answer(text, parse_mode="HTML")
    except Exception as e:
        logger.error(f"Error in show_reviews: {e}")
        await message.answer("Произошла ошибка. Попробуйте позже.")


@router.callback_query(F.data.startswith("review_"))
async def start_review(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    """Начало создания отзыва"""
    try:
        appointment_id = int(callback.data.split("_")[1])
        
        appointment = await session.get(Appointment, appointment_id)
        if not appointment:
            await callback.answer("Запись не найдена", show_alert=True)
            return
        
        if appointment.user.telegram_id != callback.from_user.id:
            await callback.answer("Это не ваша запись", show_alert=True)
            return
        
        if appointment.status != AppointmentStatus.COMPLETED:
            await callback.answer("Можно оставить отзыв только после завершенного визита", show_alert=True)
            return
        
        if appointment.review:
            await callback.answer("Вы уже оставили отзыв на эту запись", show_alert=True)
            return
        
        await state.update_data(appointment_id=appointment_id)
        await state.set_state(ReviewStates.rating)
        
        await callback.message.edit_text(
            "⭐ <b>Оцените качество услуги</b>\n\n"
            "Выберите количество звезд (1-5):",
            parse_mode="HTML"
        )
        await callback.message.edit_reply_markup(reply_markup=get_review_rating_keyboard(appointment_id))
        await callback.answer()
    except Exception as e:
        logger.error(f"Error in start_review: {e}")
        await callback.answer("Ошибка создания отзыва", show_alert=True)


@router.callback_query(F.data.startswith("rating_"))
async def set_rating(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    """Установка рейтинга"""
    try:
        parts = callback.data.split("_")
        appointment_id = int(parts[1])
        rating = int(parts[2])
        
        if rating < 1 or rating > 5:
            await callback.answer("Рейтинг должен быть от 1 до 5", show_alert=True)
            return
        
        await state.update_data(rating=rating)
        await state.set_state(ReviewStates.text)
        
        await callback.message.edit_text(
            f"⭐ Вы поставили {rating} {'звезд' if rating > 1 else 'звезду'}\n\n"
            "💬 <b>Напишите отзыв (или нажмите 'Пропустить'):</b>",
            parse_mode="HTML"
        )
        await callback.message.edit_reply_markup(None)
        await callback.answer()
    except Exception as e:
        logger.error(f"Error in set_rating: {e}")
        await callback.answer("Ошибка установки рейтинга", show_alert=True)


@router.message(ReviewStates.text)
async def set_review_text(message: Message, session: AsyncSession, state: FSMContext):
    """Установка текста отзыва"""
    try:
        data = await state.get_data()
        appointment_id = data.get("appointment_id")
        rating = data.get("rating")
        
        if not appointment_id or not rating:
            await message.answer("Ошибка данных. Начните заново.")
            await state.clear()
            return
        
        appointment = await session.get(Appointment, appointment_id)
        if not appointment:
            await message.answer("Запись не найдена")
            await state.clear()
            return
        
        review_text = message.text if message.text != "Пропустить" else None
        
        # Создаем отзыв
        review = Review(
            user_id=appointment.user_id,
            appointment_id=appointment_id,
            rating=rating,
            text=review_text,
            status=ReviewStatus.PENDING
        )
        session.add(review)
        await session.commit()
        await session.refresh(review)
        
        # Создаем скидку за отзыв
        discount = Discount(
            user_id=appointment.user_id,
            amount=0,  # Будет рассчитано при следующей записи
            percent=settings.REVIEW_DISCOUNT_PERCENT,
            source="review",
            source_id=review.id
        )
        session.add(discount)
        await session.commit()
        
        # Уведомляем мастера
        notification_service = MasterNotificationService(message.bot)
        await notification_service.notify_new_review(session, review)
        
        await state.clear()
        
        await message.answer(
            f"""
━━━━━━━━━━━━━━━━━━━━
✅ <b>СПАСИБО ЗА ОТЗЫВ!</b> ✅
━━━━━━━━━━━━━━━━━━━━

⭐ <b>Ваша оценка:</b>
   {rating} {'звезд' if rating > 1 else 'звезда'}

━━━━━━━━━━━━━━━━━━━━
🎁 <b>БОНУС!</b>
━━━━━━━━━━━━━━━━━━━━

Вы получили скидку <b>{settings.REVIEW_DISCOUNT_PERCENT}%</b> на следующий визит!

━━━━━━━━━━━━━━━━━━━━
📝 <b>Важно:</b> Отзыв будет опубликован после модерации.
━━━━━━━━━━━━━━━━━━━━
""",
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Error in set_review_text: {e}")
        await session.rollback()
        await message.answer("Произошла ошибка при сохранении отзыва")
        await state.clear()


@router.callback_query(F.data == "cancel_review")
async def cancel_review(callback: CallbackQuery, state: FSMContext):
    """Отмена создания отзыва"""
    await state.clear()
    await callback.message.edit_text("❌ Создание отзыва отменено.")
    await callback.message.edit_reply_markup(None)
    await callback.answer()



