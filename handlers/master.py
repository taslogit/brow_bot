"""
Хендлеры для мастера
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from datetime import datetime, timedelta
from typing import Optional

from models import (
    User, Appointment, AppointmentStatus, Review, ReviewStatus,
    MasterNotification, MasterTip, Service, Discount
)
from keyboards import (
    get_master_menu_keyboard, get_master_appointment_actions_keyboard,
    get_review_moderation_keyboard
)
from utils import format_appointment_info, format_user_info
from master_notifications import MasterNotificationService
from master_tips import MasterTipsService
from config import settings
import logging

logger = logging.getLogger(__name__)

router = Router()


class MasterNotesStates(StatesGroup):
    """Состояния для заметок мастера"""
    waiting_for_notes = State()


async def is_master(user_id: int, session: AsyncSession = None) -> bool:
    """Проверка, является ли пользователь мастером"""
    # Сначала проверяем по ID из настроек
    if user_id == settings.MASTER_TELEGRAM_ID:
        return True
    
    # Если передан session, проверяем по username из БД
    if session:
        try:
            from handlers.admin import get_master_username, get_master_by_username
            from sqlalchemy import select
            from models import SystemSettings
            
            # Получаем telegram_id мастера из настроек БД
            result = await session.execute(
                select(SystemSettings).filter(SystemSettings.key == "master_telegram_id")
            )
            setting = result.scalar_one_or_none()
            if setting and setting.value:
                if user_id == int(setting.value):
                    return True
            
            # Получаем username мастера
            master_username = await get_master_username(session)
            if master_username:
                master_user = await get_master_by_username(session, master_username)
                if master_user and master_user.telegram_id == user_id:
                    return True
        except Exception as e:
            logger.error(f"Error checking master by username: {e}")
    
    return False


@router.message(Command("master"))
async def master_menu(message: Message, session: AsyncSession):
    """Меню мастера"""
    if not await is_master(message.from_user.id, session):
        await message.answer("У вас нет доступа к этой команде.")
        return
    
    await message.answer(
        "👩‍💼 <b>Панель мастера</b>\n\nВыберите действие:",
        reply_markup=get_master_menu_keyboard(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "master_today_appointments")
async def master_today_appointments(callback: CallbackQuery, session: AsyncSession):
    """Записи на сегодня"""
    if not await is_master(callback.from_user.id, session):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    try:
        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start + timedelta(days=1)
        
        result = await session.execute(
            select(Appointment)
            .filter(
                and_(
                    Appointment.appointment_date >= today_start,
                    Appointment.appointment_date < today_end,
                    Appointment.status.in_([AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED])
                )
            )
            .order_by(Appointment.appointment_date)
        )
        appointments = list(result.scalars().all())
        
        if not appointments:
            await callback.message.edit_text(
                "📅 <b>Записи на сегодня</b>\n\n"
                "На сегодня нет записей! 🎉",
                parse_mode="HTML"
            )
            await callback.message.edit_reply_markup(None)
            await callback.answer()
            return
        
        text = f"📅 <b>Записи на сегодня ({len(appointments)}):</b>\n\n"
        
        for apt in appointments:
            time_str = apt.appointment_date.strftime("%H:%M")
            user_name = apt.user.first_name or "Не указано"
            text += f"⏰ <b>{time_str}</b> - {user_name}\n"
            text += f"   💅 {apt.service.name}\n"
            text += f"   📱 @{apt.user.username or 'не указан'}\n\n"
        
        await callback.message.edit_text(text, parse_mode="HTML")
        await callback.message.edit_reply_markup(None)
        await callback.answer()
    except Exception as e:
        logger.error(f"Error in master_today_appointments: {e}")
        await callback.answer("Ошибка загрузки записей", show_alert=True)


@router.callback_query(F.data == "master_all_appointments")
async def master_all_appointments(callback: CallbackQuery, session: AsyncSession):
    """Все записи"""
    if not await is_master(callback.from_user.id, session):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    try:
        result = await session.execute(
            select(Appointment)
            .order_by(Appointment.appointment_date.desc())
            .limit(20)
        )
        appointments = list(result.scalars().all())
        
        if not appointments:
            await callback.message.edit_text("Нет записей")
            await callback.message.edit_reply_markup(None)
            await callback.answer()
            return
        
        text = f"📅 <b>Последние записи ({len(appointments)}):</b>\n\n"
        
        for apt in appointments:
            date_str = apt.appointment_date.strftime("%d.%m %H:%M")
            user_name = apt.user.first_name or "Не указано"
            status_emoji = {
                "pending": "⏳",
                "confirmed": "✅",
                "completed": "✔️",
                "cancelled": "❌"
            }.get(apt.status.value, "❓")
            
            text += f"{status_emoji} <b>{date_str}</b> - {user_name}\n"
            text += f"   💅 {apt.service.name}\n\n"
        
        await callback.message.edit_text(text, parse_mode="HTML")
        await callback.message.edit_reply_markup(None)
        await callback.answer()
    except Exception as e:
        logger.error(f"Error in master_all_appointments: {e}")
        await callback.answer("Ошибка загрузки записей", show_alert=True)


@router.callback_query(F.data.startswith("master_confirm_"))
async def master_confirm_appointment(callback: CallbackQuery, session: AsyncSession):
    """Подтверждение записи мастером"""
    if not await is_master(callback.from_user.id, session):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    try:
        appointment_id = int(callback.data.split("_")[2])
        appointment = await session.get(Appointment, appointment_id)
        
        if not appointment:
            await callback.answer("Запись не найдена", show_alert=True)
            return
        
        appointment.status = AppointmentStatus.CONFIRMED
        await session.commit()
        
        # Отправляем уведомление клиенту
        try:
            await callback.bot.send_message(
                chat_id=appointment.user.telegram_id,
                text=f"✅ Ваша запись подтверждена!\n\n{format_appointment_info(appointment)}",
                parse_mode="HTML"
            )
        except:
            pass
        
        await callback.answer("Запись подтверждена ✅")
        await callback.message.edit_text(
            f"✅ Запись подтверждена\n\n{format_appointment_info(appointment)}",
            parse_mode="HTML"
        )
        await callback.message.edit_reply_markup(None)
    except Exception as e:
        logger.error(f"Error in master_confirm_appointment: {e}")
        await session.rollback()
        await callback.answer("Ошибка подтверждения", show_alert=True)


@router.callback_query(F.data.startswith("master_complete_"))
async def master_complete_appointment(callback: CallbackQuery, session: AsyncSession):
    """Завершение записи мастером"""
    if not await is_master(callback.from_user.id, session):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    try:
        appointment_id = int(callback.data.split("_")[2])
        appointment = await session.get(Appointment, appointment_id)
        
        if not appointment:
            await callback.answer("Запись не найдена", show_alert=True)
            return
        
        appointment.status = AppointmentStatus.COMPLETED
        await session.flush()
        
        # Начисляем баллы лояльности
        from sqlalchemy import func
        
        result = await session.execute(
            select(LoyaltyPoints).filter(LoyaltyPoints.user_id == appointment.user_id)
        )
        loyalty = result.scalar_one_or_none()
        
        if not loyalty:
            loyalty = LoyaltyPoints(user_id=appointment.user_id)
            session.add(loyalty)
        
        # Начисляем баллы (10 баллов за посещение)
        points_to_add = 10
        loyalty.total_points += points_to_add
        loyalty.current_points += points_to_add
        
        # Обновляем уровень лояльности
        completed_count = await session.execute(
            select(func.count(Appointment.id))
            .filter(
                Appointment.user_id == appointment.user_id,
                Appointment.status == AppointmentStatus.COMPLETED
            )
        )
        completed = completed_count.scalar() or 0
        
        if completed >= 20:
            loyalty.level = LoyaltyLevel.PLATINUM
        elif completed >= 10:
            loyalty.level = LoyaltyLevel.GOLD
        elif completed >= 5:
            loyalty.level = LoyaltyLevel.SILVER
        else:
            loyalty.level = LoyaltyLevel.BRONZE
        
        await session.commit()
        
        # Отправляем запрос на отзыв клиенту
        try:
            await callback.bot.send_message(
                chat_id=appointment.user.telegram_id,
                text=(
                    "✅ Сеанс завершен!\n\n"
                    "⭐ Пожалуйста, оставьте отзыв о работе мастера.\n"
                    "🎁 За отзыв вы получите скидку 10% на следующий визит!\n\n"
                    "Перейдите в раздел '📋 Мои записи' и выберите завершенную запись."
                )
            )
        except:
            pass
        
        await callback.answer("Запись завершена ✅")
        await callback.message.edit_text(
            f"✅ Запись завершена\n\n{format_appointment_info(appointment)}",
            parse_mode="HTML"
        )
        await callback.message.edit_reply_markup(None)
    except Exception as e:
        logger.error(f"Error in master_complete_appointment: {e}")
        await session.rollback()
        await callback.answer("Ошибка завершения", show_alert=True)


@router.callback_query(F.data.startswith("master_notes_"))
async def master_add_notes(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    """Добавление заметок к записи"""
    if not await is_master(callback.from_user.id, session):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    try:
        appointment_id = int(callback.data.split("_")[2])
        appointment = await session.get(Appointment, appointment_id)
        
        if not appointment:
            await callback.answer("Запись не найдена", show_alert=True)
            return
        
        await state.update_data(appointment_id=appointment_id)
        await state.set_state(MasterNotesStates.waiting_for_notes)
        
        await callback.message.edit_text(
            f"📝 <b>Добавить заметки к записи</b>\n\n"
            f"{format_appointment_info(appointment)}\n\n"
            f"Напишите заметки (предпочтения клиента, особенности и т.д.):",
            parse_mode="HTML"
        )
        await callback.message.edit_reply_markup(None)
        await callback.answer()
    except Exception as e:
        logger.error(f"Error in master_add_notes: {e}")
        await callback.answer("Ошибка", show_alert=True)


@router.message(MasterNotesStates.waiting_for_notes)
async def save_master_notes(message: Message, session: AsyncSession, state: FSMContext):
    """Сохранение заметок мастера"""
    if not await is_master(message.from_user.id, session):
        await state.clear()
        return
    
    try:
        data = await state.get_data()
        appointment_id = data.get("appointment_id")
        
        if not appointment_id:
            await message.answer("Ошибка данных")
            await state.clear()
            return
        
        appointment = await session.get(Appointment, appointment_id)
        if not appointment:
            await message.answer("Запись не найдена")
            await state.clear()
            return
        
        appointment.master_notes = message.text
        await session.commit()
        
        await message.answer(
            f"✅ Заметки сохранены!\n\n{format_appointment_info(appointment)}",
            parse_mode="HTML"
        )
        await state.clear()
    except Exception as e:
        logger.error(f"Error in save_master_notes: {e}")
        await session.rollback()
        await message.answer("Ошибка сохранения заметок")
        await state.clear()


@router.callback_query(F.data == "master_reviews")
async def master_reviews(callback: CallbackQuery, session: AsyncSession):
    """Модерация отзывов"""
    if not await is_master(callback.from_user.id, session):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    try:
        result = await session.execute(
            select(Review)
            .filter(Review.status == ReviewStatus.PENDING)
            .order_by(Review.created_at.desc())
            .limit(10)
        )
        reviews = list(result.scalars().all())
        
        if not reviews:
            await callback.message.edit_text(
                "⭐ <b>Модерация отзывов</b>\n\n"
                "Нет отзывов на модерации! ✅",
                parse_mode="HTML"
            )
            await callback.message.edit_reply_markup(None)
            await callback.answer()
            return
        
        # Показываем первый отзыв
        review = reviews[0]
        stars = "⭐" * review.rating
        user_name = review.user.first_name or "Не указано"
        date_str = review.created_at.strftime("%d.%m.%Y")
        
        text = f"""
⭐ <b>Отзыв на модерации</b>

{stars} <b>{user_name}</b> ({date_str})
"""
        if review.text:
            text += f"\n💬 {review.text}\n"
        
        text += f"\nID: #{review.id}"
        
        await callback.message.edit_text(text, parse_mode="HTML")
        await callback.message.edit_reply_markup(
            reply_markup=get_review_moderation_keyboard(review.id)
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Error in master_reviews: {e}")
        await callback.answer("Ошибка загрузки отзывов", show_alert=True)


@router.callback_query(F.data.startswith("approve_review_"))
async def approve_review(callback: CallbackQuery, session: AsyncSession):
    """Одобрение отзыва"""
    if not await is_master(callback.from_user.id, session):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    try:
        review_id = int(callback.data.split("_")[2])
        review = await session.get(Review, review_id)
        
        if not review:
            await callback.answer("Отзыв не найден", show_alert=True)
            return
        
        review.status = ReviewStatus.APPROVED
        await session.commit()
        
        await callback.answer("Отзыв одобрен ✅")
        await callback.message.edit_text(
            "✅ Отзыв одобрен и опубликован!",
            parse_mode="HTML"
        )
        await callback.message.edit_reply_markup(None)
    except Exception as e:
        logger.error(f"Error in approve_review: {e}")
        await session.rollback()
        await callback.answer("Ошибка одобрения", show_alert=True)


@router.callback_query(F.data.startswith("reject_review_"))
async def reject_review(callback: CallbackQuery, session: AsyncSession):
    """Отклонение отзыва"""
    if not await is_master(callback.from_user.id, session):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    try:
        review_id = int(callback.data.split("_")[2])
        review = await session.get(Review, review_id)
        
        if not review:
            await callback.answer("Отзыв не найден", show_alert=True)
            return
        
        review.status = ReviewStatus.REJECTED
        await session.commit()
        
        await callback.answer("Отзыв отклонен")
        await callback.message.edit_text(
            "❌ Отзыв отклонен",
            parse_mode="HTML"
        )
        await callback.message.edit_reply_markup(None)
    except Exception as e:
        logger.error(f"Error in reject_review: {e}")
        await session.rollback()
        await callback.answer("Ошибка отклонения", show_alert=True)


@router.callback_query(F.data == "master_tips")
async def master_tips(callback: CallbackQuery, session: AsyncSession):
    """Подсказки для мастера"""
    if not await is_master(callback.from_user.id, session):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    try:
        tips_service = MasterTipsService()
        tips = await tips_service.get_all_tips(session)
        
        if not tips:
            await callback.message.edit_text("Нет доступных подсказок")
            await callback.message.edit_reply_markup(None)
            await callback.answer()
            return
        
        # Показываем первую подсказку
        tip = tips[0]
        text = await tips_service.format_tip_message(tip)
        
        await callback.message.edit_text(f"💡 <b>Подсказка</b>\n\n{text}", parse_mode="HTML")
        await callback.message.edit_reply_markup(None)
        await callback.answer()
    except Exception as e:
        logger.error(f"Error in master_tips: {e}")
        await callback.answer("Ошибка загрузки подсказок", show_alert=True)


@router.callback_query(F.data == "master_stats")
async def master_stats(callback: CallbackQuery, session: AsyncSession):
    """Статистика для мастера"""
    if not await is_master(callback.from_user.id, session):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    try:
        # Общее количество клиентов
        clients_count = await session.execute(select(func.count(User.id)))
        clients = clients_count.scalar() or 0
        
        # Записи
        total_appointments = await session.execute(select(func.count(Appointment.id)))
        total_apt = total_appointments.scalar() or 0
        
        completed_apt = await session.execute(
            select(func.count(Appointment.id))
            .filter(Appointment.status == AppointmentStatus.COMPLETED)
        )
        completed = completed_apt.scalar() or 0
        
        # Средний рейтинг
        avg_rating = await session.execute(
            select(func.avg(Review.rating))
            .filter(Review.status == ReviewStatus.APPROVED)
        )
        rating = avg_rating.scalar() or 0
        
        # Доход (сумма завершенных записей)
        revenue = await session.execute(
            select(func.sum(Appointment.final_price))
            .filter(Appointment.status == AppointmentStatus.COMPLETED)
        )
        total_revenue = revenue.scalar() or 0
        
        text = f"""
📊 <b>Статистика</b>

👥 <b>Клиентов:</b> {clients}
📅 <b>Всего записей:</b> {total_apt}
✅ <b>Завершено:</b> {completed}
⭐ <b>Средний рейтинг:</b> {rating:.1f}/5.0
💰 <b>Общий доход:</b> {total_revenue:.0f}₽
"""
        
        await callback.message.edit_text(text, parse_mode="HTML")
        await callback.message.edit_reply_markup(None)
        await callback.answer()
    except Exception as e:
        logger.error(f"Error in master_stats: {e}")
        await callback.answer("Ошибка загрузки статистики", show_alert=True)


@router.callback_query(F.data == "master_back")
async def master_back(callback: CallbackQuery):
    """Возврат в меню мастера"""
    if not await is_master(callback.from_user.id, session):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    await callback.message.edit_text(
        "👩‍💼 <b>Панель мастера</b>\n\nВыберите действие:",
        reply_markup=get_master_menu_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()



