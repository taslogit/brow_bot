"""
Хендлеры для работы с записями
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta
from typing import Optional

from models import User, Service, Appointment, AppointmentStatus, Discount
from keyboards import (
    get_services_keyboard, get_date_keyboard, get_time_keyboard,
    get_confirm_appointment_keyboard, get_my_appointments_keyboard,
    get_appointment_actions_keyboard, get_main_menu_keyboard
)
from utils import get_available_times, format_appointment_info
from master_notifications import MasterNotificationService
import logging

logger = logging.getLogger(__name__)

router = Router()


class AppointmentStates(StatesGroup):
    """Состояния для записи"""
    selecting_service = State()
    selecting_date = State()
    selecting_time = State()
    confirming = State()


@router.message(F.text == "📅 Записаться на прием")
async def start_appointment(message: Message, session: AsyncSession, state: FSMContext):
    """Начало процесса записи"""
    try:
        # Получаем активные услуги
        result = await session.execute(
            select(Service).filter(Service.is_active == True)
        )
        services = list(result.scalars().all())
        
        if not services:
            await message.answer("К сожалению, услуги временно недоступны.")
            return
        
        await state.set_state(AppointmentStates.selecting_service)
        await message.answer(
            """
━━━━━━━━━━━━━━━━━━━━
💅 <b>ВЫБЕРИТЕ УСЛУГУ</b>
━━━━━━━━━━━━━━━━━━━━

Выберите услугу из списка ниже 👇
""",
            reply_markup=get_services_keyboard(services),
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Error in start_appointment: {e}")
        await message.answer("Произошла ошибка. Попробуйте позже.")


@router.callback_query(F.data.startswith("service_"))
async def select_service(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    """Выбор услуги"""
    try:
        service_id = int(callback.data.split("_")[1])
        
        service = await session.get(Service, service_id)
        if not service or not service.is_active:
            await callback.answer("Услуга недоступна", show_alert=True)
            return
        
        await state.update_data(service_id=service_id)
        await state.set_state(AppointmentStates.selecting_date)
        
        await callback.message.edit_text(
            f"""
━━━━━━━━━━━━━━━━━━━━
💅 <b>ВЫБРАНА УСЛУГА</b>
━━━━━━━━━━━━━━━━━━━━

<b>Название:</b>
   {service.name}

<b>Цена:</b>
   {service.price}₽

<b>Длительность:</b>
   {service.duration_minutes} минут

━━━━━━━━━━━━━━━━━━━━
📅 <b>ВЫБЕРИТЕ ДАТУ</b>
━━━━━━━━━━━━━━━━━━━━
""",
            parse_mode="HTML"
        )
        await callback.message.edit_reply_markup(reply_markup=get_date_keyboard())
        await callback.answer()
    except Exception as e:
        logger.error(f"Error in select_service: {e}")
        await callback.answer("Ошибка выбора услуги", show_alert=True)


@router.callback_query(F.data.startswith("date_"))
async def select_date(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    """Выбор даты"""
    try:
        date_str = callback.data.split("_", 1)[1]
        selected_date = datetime.strptime(date_str, "%Y-%m-%d")
        
        data = await state.get_data()
        service_id = data.get("service_id")
        
        if not service_id:
            await callback.answer("Сначала выберите услугу", show_alert=True)
            return
        
        service = await session.get(Service, service_id)
        if not service:
            await callback.answer("Услуга не найдена", show_alert=True)
            return
        
        # Получаем доступное время
        available_times = await get_available_times(session, selected_date, service.duration_minutes)
        
        if not available_times:
            await callback.answer("На эту дату нет свободного времени", show_alert=True)
            return
        
        await state.update_data(selected_date=date_str)
        await state.set_state(AppointmentStates.selecting_time)
        
        await callback.message.edit_text(
            f"📅 <b>Выбрана дата:</b> {selected_date.strftime('%d.%m.%Y')}\n\n"
            f"⏰ <b>Выберите время:</b>",
            parse_mode="HTML"
        )
        await callback.message.edit_reply_markup(
            reply_markup=get_time_keyboard(selected_date, available_times)
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Error in select_date: {e}")
        await callback.answer("Ошибка выбора даты", show_alert=True)


@router.callback_query(F.data.startswith("time_"))
async def select_time(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    """Выбор времени"""
    try:
        time_str = callback.data.split("_", 1)[1]
        
        data = await state.get_data()
        service_id = data.get("service_id")
        date_str = data.get("selected_date")
        
        if not service_id or not date_str:
            await callback.answer("Ошибка данных", show_alert=True)
            return
        
        service = await session.get(Service, service_id)
        user_result = await session.execute(
            select(User).filter(User.telegram_id == callback.from_user.id)
        )
        user = user_result.scalar_one_or_none()
        
        if not user:
            await callback.answer("Пользователь не найден", show_alert=True)
            return
        
        # Формируем дату и время
        date_obj = datetime.strptime(date_str, "%Y-%m-%d")
        hour, minute = map(int, time_str.split(":"))
        appointment_date = date_obj.replace(hour=hour, minute=minute)
        
        # Проверяем, что время в будущем
        if appointment_date <= datetime.now():
            await callback.answer("Нельзя записаться на прошедшее время", show_alert=True)
            return
        
        # Ищем доступные скидки
        discount_result = await session.execute(
            select(Discount).filter(
                Discount.user_id == user.id,
                Discount.used == False,
                (Discount.expires_at.is_(None) | (Discount.expires_at > datetime.now()))
            ).order_by(Discount.created_at)
        )
        discount = discount_result.scalar_one_or_none()
        
        original_price = service.price
        discount_amount = 0.0
        
        if discount:
            if discount.percent:
                discount_amount = original_price * (discount.percent / 100)
            else:
                discount_amount = min(discount.amount, original_price)
        
        final_price = original_price - discount_amount
        
        await state.update_data(
            time_str=time_str,
            appointment_date=appointment_date.isoformat(),
            original_price=original_price,
            discount_amount=discount_amount,
            final_price=final_price,
            discount_id=discount.id if discount else None
        )
        await state.set_state(AppointmentStates.confirming)
        
        # Формируем текст подтверждения
        confirm_text = f"""
✅ <b>Подтвердите запись:</b>

💅 <b>Услуга:</b> {service.name}
📅 <b>Дата:</b> {appointment_date.strftime('%d.%m.%Y')}
⏰ <b>Время:</b> {time_str}
⏱ <b>Длительность:</b> {service.duration_minutes} минут
💰 <b>Цена:</b> {original_price}₽
"""
        
        if discount_amount > 0:
            confirm_text += f"🎁 <b>Скидка:</b> {discount_amount}₽\n"
        
        confirm_text += f"\n💰 <b>К оплате:</b> {final_price}₽"
        
        await callback.message.edit_text(confirm_text, parse_mode="HTML")
        await callback.message.edit_reply_markup(
            reply_markup=get_confirm_appointment_keyboard()
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Error in select_time: {e}")
        await callback.answer("Ошибка выбора времени", show_alert=True)


@router.callback_query(F.data == "confirm_appointment")
async def confirm_appointment(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    """Подтверждение записи"""
    try:
        data = await state.get_data()
        
        service_id = data.get("service_id")
        appointment_date_str = data.get("appointment_date")
        original_price = data.get("original_price")
        discount_amount = data.get("discount_amount", 0)
        final_price = data.get("final_price")
        discount_id = data.get("discount_id")
        
        if not all([service_id, appointment_date_str, original_price, final_price]):
            await callback.answer("Ошибка данных", show_alert=True)
            return
        
        user_result = await session.execute(
            select(User).filter(User.telegram_id == callback.from_user.id)
        )
        user = user_result.scalar_one_or_none()
        
        if not user:
            await callback.answer("Пользователь не найден", show_alert=True)
            return
        
        appointment_date = datetime.fromisoformat(appointment_date_str)
        
        # Создаем запись
        appointment = Appointment(
            user_id=user.id,
            service_id=service_id,
            appointment_date=appointment_date,
            status=AppointmentStatus.PENDING,
            original_price=original_price,
            discount_amount=discount_amount,
            final_price=final_price
        )
        session.add(appointment)
        await session.flush()
        
        # Используем скидку, если есть
        if discount_id:
            discount = await session.get(Discount, discount_id)
            if discount:
                discount.used = True
                discount.used_at = datetime.now()
                discount.used_in_appointment_id = appointment.id
        
        await session.commit()
        await session.refresh(appointment)
        
        # Отправляем уведомление мастеру
        notification_service = MasterNotificationService(callback.bot)
        await notification_service.notify_new_appointment(session, appointment)
        
        await state.clear()
        
        await callback.message.edit_text(
            f"""
━━━━━━━━━━━━━━━━━━━━
✅ <b>ЗАПИСЬ СОЗДАНА!</b> ✅
━━━━━━━━━━━━━━━━━━━━

{format_appointment_info(appointment)}

━━━━━━━━━━━━━━━━━━━━
📱 <b>Напоминания:</b>
━━━━━━━━━━━━━━━━━━━━

Вы получите напоминание:
   • За 24 часа до записи
   • За 2 часа до записи

━━━━━━━━━━━━━━━━━━━━
💡 <b>Совет:</b> Можете посмотреть все свои записи в разделе "📋 Мои записи"
━━━━━━━━━━━━━━━━━━━━
""",
            parse_mode="HTML"
        )
        await callback.message.edit_reply_markup(None)
        await callback.answer("Запись успешно создана! ✅")
    except Exception as e:
        logger.error(f"Error in confirm_appointment: {e}")
        await session.rollback()
        await callback.answer("Ошибка создания записи", show_alert=True)


@router.callback_query(F.data == "cancel_appointment")
async def cancel_appointment_creation(callback: CallbackQuery, state: FSMContext):
    """Отмена создания записи"""
    await state.clear()
    await callback.message.edit_text("❌ Создание записи отменено.")
    await callback.message.edit_reply_markup(None)
    await callback.answer()


@router.message(F.text == "📋 Мои записи")
async def my_appointments(message: Message, session: AsyncSession):
    """Просмотр записей пользователя"""
    try:
        user_result = await session.execute(
            select(User).filter(User.telegram_id == message.from_user.id)
        )
        user = user_result.scalar_one_or_none()
        
        if not user:
            await message.answer("Пользователь не найден. Используйте /start")
            return
        
        # Получаем все записи пользователя
        appointments_result = await session.execute(
            select(Appointment)
            .filter(Appointment.user_id == user.id)
            .order_by(Appointment.appointment_date.desc())
            .limit(20)
        )
        appointments = list(appointments_result.scalars().all())
        
        if not appointments:
            await message.answer(
                """
━━━━━━━━━━━━━━━━━━━━
📋 <b>МОИ ЗАПИСИ</b>
━━━━━━━━━━━━━━━━━━━━

У вас пока нет записей.

━━━━━━━━━━━━━━━━━━━━
💡 <b>Совет:</b> Запишитесь на прием через меню! 📅
━━━━━━━━━━━━━━━━━━━━
""",
                parse_mode="HTML"
            )
            return
        
        await message.answer(
            """
━━━━━━━━━━━━━━━━━━━━
📋 <b>ВАШИ ЗАПИСИ</b>
━━━━━━━━━━━━━━━━━━━━

Выберите запись для просмотра деталей:
""",
            reply_markup=get_my_appointments_keyboard(appointments),
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Error in my_appointments: {e}")
        await message.answer("Произошла ошибка. Попробуйте позже.")


@router.callback_query(F.data.startswith("appointment_"))
async def view_appointment(callback: CallbackQuery, session: AsyncSession):
    """Просмотр деталей записи"""
    try:
        appointment_id = int(callback.data.split("_")[1])
        
        appointment = await session.get(Appointment, appointment_id)
        if not appointment:
            await callback.answer("Запись не найдена", show_alert=True)
            return
        
        # Проверяем, что это запись пользователя
        if appointment.user.telegram_id != callback.from_user.id:
            await callback.answer("Это не ваша запись", show_alert=True)
            return
        
        can_cancel = appointment.status in [AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED]
        can_review = appointment.status == AppointmentStatus.COMPLETED and not appointment.review
        
        text = format_appointment_info(appointment)
        
        if can_cancel or can_review:
            await callback.message.edit_text(text, parse_mode="HTML")
            await callback.message.edit_reply_markup(
                reply_markup=get_appointment_actions_keyboard(appointment_id, can_cancel)
            )
        else:
            await callback.message.edit_text(text, parse_mode="HTML")
            await callback.message.edit_reply_markup(None)
        
        await callback.answer()
    except Exception as e:
        logger.error(f"Error in view_appointment: {e}")
        await callback.answer("Ошибка просмотра записи", show_alert=True)


@router.callback_query(F.data.startswith("cancel_appointment_"))
async def cancel_existing_appointment(callback: CallbackQuery, session: AsyncSession):
    """Отмена существующей записи"""
    try:
        appointment_id = int(callback.data.split("_")[2])
        
        appointment = await session.get(Appointment, appointment_id)
        if not appointment:
            await callback.answer("Запись не найдена", show_alert=True)
            return
        
        if appointment.user.telegram_id != callback.from_user.id:
            await callback.answer("Это не ваша запись", show_alert=True)
            return
        
        if appointment.status not in [AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED]:
            await callback.answer("Эту запись нельзя отменить", show_alert=True)
            return
        
        appointment.status = AppointmentStatus.CANCELLED
        appointment.cancelled_at = datetime.now()
        await session.commit()
        
        # Уведомляем мастера
        notification_service = MasterNotificationService(callback.bot)
        await notification_service.notify_cancellation(session, appointment)
        
        await callback.message.edit_text(
            f"❌ Запись отменена.\n\n{format_appointment_info(appointment)}",
            parse_mode="HTML"
        )
        await callback.message.edit_reply_markup(None)
        await callback.answer("Запись отменена")
    except Exception as e:
        logger.error(f"Error in cancel_existing_appointment: {e}")
        await session.rollback()
        await callback.answer("Ошибка отмены записи", show_alert=True)



