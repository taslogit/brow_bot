"""
FastAPI приложение для Telegram Mini App
"""
from fastapi import FastAPI, Request, HTTPException, Depends, Body
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
import logging
from datetime import datetime, timedelta

from config import settings
from database import get_db
from models import (
    User, Service, Appointment, Review, WorkingHours, AppointmentStatus, ReviewStatus, Discount,
    Portfolio, Subscription, ChatMessage, PromoCode, PromoCodeUsage, LoyaltyPoints, LoyaltyLevel, Language
)
from utils import generate_referral_code

logger = logging.getLogger(__name__)

app = FastAPI(title="Brow Bot Mini App")

# Pydantic models
class AppointmentCreate(BaseModel):
    telegram_id: int
    service_id: int
    appointment_date: str

# Статические файлы
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/", response_class=HTMLResponse)
async def index():
    """Главная страница Mini App"""
    with open("templates/index.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


@app.get("/favicon.ico")
async def favicon():
    """Favicon для браузера"""
    from fastapi.responses import Response
    # Возвращаем пустой ответ, чтобы убрать ошибку 404
    return Response(content="", media_type="image/x-icon")


@app.get("/api/user")
async def get_user(
    telegram_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Получить информацию о пользователе"""
    try:
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            # Создаем нового пользователя
            referral_code = generate_referral_code()
            user = User(
                telegram_id=telegram_id,
                referral_code=referral_code
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)
        
        return {
            "id": user.id,
            "telegram_id": user.telegram_id,
            "username": user.username,
            "first_name": user.first_name,
            "referral_code": user.referral_code,
            "referral_points": user.referral_points
        }
    except Exception as e:
        logger.error(f"Error getting user: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/services")
async def get_services(session: AsyncSession = Depends(get_db)):
    """Получить список услуг"""
    try:
        result = await session.execute(
            select(Service).filter(Service.is_active == True)
        )
        services = result.scalars().all()
        
        return [
            {
                "id": s.id,
                "name": s.name,
                "description": s.description,
                "duration_minutes": s.duration_minutes,
                "price": float(s.price)
            }
            for s in services
        ]
    except Exception as e:
        logger.error(f"Error getting services: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/appointments")
async def get_appointments(
    telegram_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Получить записи пользователя"""
    try:
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()

        if not user:
            return []

        result = await session.execute(
            select(Appointment)
            .filter(Appointment.user_id == user.id)
            .order_by(Appointment.appointment_date.desc())
        )
        appointments = result.scalars().all()

        # Проверяем наличие отзывов для каждой записи
        appointment_ids = [apt.id for apt in appointments]
        reviews_result = await session.execute(
            select(Review.appointment_id)
            .filter(Review.appointment_id.in_(appointment_ids))
        )
        reviewed_appointment_ids = {r for r in reviews_result.scalars().all() if r}

        return [
            {
                "id": apt.id,
                "service_name": apt.service.name,
                "appointment_date": apt.appointment_date.isoformat(),
                "status": apt.status.value,
                "final_price": float(apt.final_price),
                "master_notes": apt.master_notes,
                "has_review": apt.id in reviewed_appointment_ids
            }
            for apt in appointments
        ]
    except Exception as e:
        logger.error(f"Error getting appointments: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/available-dates")
async def get_available_dates(
    service_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Получить доступные даты для записи"""
    try:
        # Получаем услугу
        result = await session.execute(
            select(Service).filter(Service.id == service_id)
        )
        service = result.scalar_one_or_none()
        
        if not service:
            raise HTTPException(status_code=404, detail="Service not found")
        
        # Получаем рабочие часы
        result = await session.execute(
            select(WorkingHours).filter(WorkingHours.is_working == True)
        )
        working_hours = result.scalars().all()
        
        # Получаем существующие записи
        start_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = start_date + timedelta(days=14)
        
        result = await session.execute(
            select(Appointment)
            .filter(
                Appointment.appointment_date >= start_date,
                Appointment.appointment_date <= end_date,
                Appointment.status.in_([AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED])
            )
        )
        existing_appointments = result.scalars().all()
        
        # Формируем доступные даты и время
        available_dates = []
        current_date = start_date
        
        while current_date <= end_date:
            day_of_week = current_date.weekday()
            wh = next((w for w in working_hours if w.day_of_week == day_of_week), None)
            
            if wh:
                # Генерируем доступные слоты времени
                start_time = datetime.strptime(wh.start_time, "%H:%M").time()
                end_time = datetime.strptime(wh.end_time, "%H:%M").time()
                
                available_times = []
                current_time = datetime.combine(current_date.date(), start_time)
                end_datetime = datetime.combine(current_date.date(), end_time)
                
                while current_time < end_datetime:
                    # Проверяем, не занят ли этот слот
                    slot_end = current_time + timedelta(minutes=service.duration_minutes)
                    
                    is_available = True
                    for apt in existing_appointments:
                        apt_start = apt.appointment_date
                        apt_end = apt_start + timedelta(minutes=apt.service.duration_minutes)
                        
                        if not (slot_end <= apt_start or current_time >= apt_end):
                            is_available = False
                            break
                    
                    if is_available and current_time > datetime.now():
                        available_times.append(current_time.strftime("%H:%M"))
                    
                    current_time += timedelta(minutes=service.duration_minutes)
                
                if available_times:
                    available_dates.append({
                        "date": current_date.strftime("%Y-%m-%d"),
                        "date_display": current_date.strftime("%d.%m.%Y"),
                        "day_name": ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"][day_of_week],
                        "times": available_times
                    })
            
            current_date += timedelta(days=1)
        
        return available_dates
    except Exception as e:
        logger.error(f"Error getting available dates: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/appointments")
async def create_appointment(
    data: AppointmentCreate,
    session: AsyncSession = Depends(get_db)
):
    """Создать запись"""
    try:
        # Получаем пользователя
        result = await session.execute(
            select(User).filter(User.telegram_id == data.telegram_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Получаем услугу
        result = await session.execute(
            select(Service).filter(Service.id == data.service_id)
        )
        service = result.scalar_one_or_none()
        
        if not service:
            raise HTTPException(status_code=404, detail="Service not found")
        
        # Парсим дату
        appointment_datetime = datetime.fromisoformat(data.appointment_date.replace('Z', '+00:00'))
        
        # Создаем запись
        appointment = Appointment(
            user_id=user.id,
            service_id=data.service_id,
            appointment_date=appointment_datetime,
            status=AppointmentStatus.PENDING,
            original_price=service.price,
            final_price=service.price
        )
        
        session.add(appointment)
        await session.commit()
        await session.refresh(appointment)
        
        return {
            "id": appointment.id,
            "message": "Запись успешно создана!"
        }
    except Exception as e:
        logger.error(f"Error creating appointment: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/appointments/{appointment_id}")
async def cancel_appointment(
    appointment_id: int,
    telegram_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Отменить запись"""
    try:
        # Получаем пользователя
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()

        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Получаем запись
        appointment = await session.get(Appointment, appointment_id)
        if not appointment:
            raise HTTPException(status_code=404, detail="Appointment not found")

        # Проверяем, что запись принадлежит пользователю
        if appointment.user_id != user.id:
            raise HTTPException(status_code=403, detail="Access denied")

        # Проверяем, можно ли отменить
        if appointment.status in [AppointmentStatus.COMPLETED, AppointmentStatus.CANCELLED]:
            raise HTTPException(status_code=400, detail="Cannot cancel this appointment")

        # Отменяем запись
        appointment.status = AppointmentStatus.CANCELLED
        appointment.cancelled_at = datetime.now()

        await session.commit()

        return {
            "message": "Запись успешно отменена",
            "appointment_id": appointment_id
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelling appointment: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/reviews")
async def create_review(
    telegram_id: int = Body(...),
    appointment_id: int = Body(None),
    rating: int = Body(...),
    text: str = Body(None),
    session: AsyncSession = Depends(get_db)
):
    """Создать отзыв"""
    try:
        # Получаем пользователя
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()

        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Валидация рейтинга
        if rating < 1 or rating > 5:
            raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")

        # Проверяем, есть ли уже отзыв для этой записи
        appointment = None
        if appointment_id:
            appointment = await session.get(Appointment, appointment_id)
            if appointment and appointment.user_id != user.id:
                raise HTTPException(status_code=403, detail="Access denied")
            
            # Проверяем, есть ли уже отзыв
            existing_review = await session.execute(
                select(Review).filter(Review.appointment_id == appointment_id)
            )
            if existing_review.scalar_one_or_none():
                raise HTTPException(status_code=400, detail="Review already exists for this appointment")

        # Создаем отзыв
        review = Review(
            user_id=user.id,
            appointment_id=appointment_id,
            rating=rating,
            text=text,
            status=ReviewStatus.PENDING
        )

        session.add(review)
        await session.flush()

        # Создаем скидку за отзыв
        from config import settings
        discount = Discount(
            user_id=user.id,
            percent=settings.REVIEW_DISCOUNT_PERCENT,
            source="review",
            source_id=review.id
        )
        session.add(discount)

        await session.commit()
        await session.refresh(review)

        return {
            "id": review.id,
            "message": "Отзыв успешно создан! Вы получили скидку."
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating review: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/reviews")
async def get_reviews(session: AsyncSession = Depends(get_db)):
    """Получить отзывы"""
    try:
        result = await session.execute(
            select(Review)
            .filter(Review.status == ReviewStatus.APPROVED)
            .order_by(Review.created_at.desc())
            .limit(20)
        )
        reviews = result.scalars().all()

        return [
            {
                "id": r.id,
                "user_name": r.user.first_name or "Аноним",
                "rating": r.rating,
                "text": r.text,
                "created_at": r.created_at.isoformat() if r.created_at else None
            }
            for r in reviews
        ]
    except Exception as e:
        logger.error(f"Error getting reviews: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Portfolio (Gallery) Endpoints
@app.get("/api/portfolio")
async def get_portfolio(session: AsyncSession = Depends(get_db)):
    """Получить портфолио работ"""
    try:
        result = await session.execute(
            select(Portfolio)
            .filter(Portfolio.is_active == True, Portfolio.is_approved == True)
            .order_by(Portfolio.display_order, Portfolio.created_at.desc())
        )
        portfolio_items = result.scalars().all()
        
        return [
            {
                "id": item.id,
                "title": item.title,
                "description": item.description,
                "photo_url": item.photo_url,
                "category": item.category
            }
            for item in portfolio_items
        ]
    except Exception as e:
        logger.error(f"Error getting portfolio: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Subscription Endpoints
@app.get("/api/subscriptions")
async def get_subscriptions(
    telegram_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Получить абонементы пользователя"""
    try:
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            return []
        
        result = await session.execute(
            select(Subscription)
            .filter(Subscription.user_id == user.id, Subscription.is_active == True)
            .order_by(Subscription.created_at.desc())
        )
        subscriptions = result.scalars().all()
        
        return [
            {
                "id": sub.id,
                "service_name": sub.service.name,
                "total_sessions": sub.total_sessions,
                "used_sessions": sub.used_sessions,
                "remaining_sessions": sub.total_sessions - sub.used_sessions,
                "price": float(sub.price),
                "expires_at": sub.expires_at.isoformat() if sub.expires_at else None
            }
            for sub in subscriptions
        ]
    except Exception as e:
        logger.error(f"Error getting subscriptions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Chat Endpoints
@app.get("/api/chat")
async def get_chat_messages(
    telegram_id: int,
    limit: int = 50,
    session: AsyncSession = Depends(get_db)
):
    """Получить сообщения чата"""
    try:
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            return []
        
        result = await session.execute(
            select(ChatMessage)
            .filter(ChatMessage.user_id == user.id)
            .order_by(ChatMessage.created_at.desc())
            .limit(limit)
        )
        messages = result.scalars().all()
        
        return [
            {
                "id": msg.id,
                "message": msg.message,
                "is_from_master": msg.is_from_master,
                "created_at": msg.created_at.isoformat() if msg.created_at else None,
                "read": msg.read
            }
            for msg in reversed(messages)
        ]
    except Exception as e:
        logger.error(f"Error getting chat messages: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat")
async def send_chat_message(
    telegram_id: int = Body(...),
    message: str = Body(...),
    session: AsyncSession = Depends(get_db)
):
    """Отправить сообщение в чат"""
    try:
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        chat_message = ChatMessage(
            user_id=user.id,
            message=message,
            is_from_master=False
        )
        
        session.add(chat_message)
        await session.commit()
        await session.refresh(chat_message)
        
        return {
            "id": chat_message.id,
            "message": "Сообщение отправлено"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error sending chat message: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=str(e))


# Promo Code Endpoints
@app.get("/api/promo-codes/validate")
async def validate_promo_code(
    code: str,
    telegram_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Проверить промокод"""
    try:
        # Получаем пользователя
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        result = await session.execute(
            select(PromoCode).filter(PromoCode.code == code.upper())
        )
        promo = result.scalar_one_or_none()
        
        if not promo:
            raise HTTPException(status_code=404, detail="Промокод не найден")
        
        if not promo.is_active:
            raise HTTPException(status_code=400, detail="Промокод неактивен")
        
        now = datetime.now()
        if promo.valid_from and now < promo.valid_from:
            raise HTTPException(status_code=400, detail="Промокод еще не действует")
        
        if promo.valid_until and now > promo.valid_until:
            raise HTTPException(status_code=400, detail="Промокод истек")
        
        if promo.max_uses and promo.used_count >= promo.max_uses:
            raise HTTPException(status_code=400, detail="Промокод исчерпан")
        
        # Проверяем, не использовал ли пользователь уже этот промокод
        result = await session.execute(
            select(PromoCodeUsage).filter(
                PromoCodeUsage.promo_code_id == promo.id,
                PromoCodeUsage.user_id == user.id
            )
        )
        if result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Вы уже использовали этот промокод")
        
        return {
            "code": promo.code,
            "discount_percent": promo.discount_percent,
            "discount_amount": promo.discount_amount,
            "description": promo.description
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error validating promo code: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Loyalty Points Endpoints
@app.get("/api/loyalty")
async def get_loyalty_info(
    telegram_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Получить информацию о баллах лояльности"""
    try:
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        result = await session.execute(
            select(LoyaltyPoints).filter(LoyaltyPoints.user_id == user.id)
        )
        loyalty = result.scalar_one_or_none()
        
        if not loyalty:
            # Создаем запись о баллах
            loyalty = LoyaltyPoints(user_id=user.id)
            session.add(loyalty)
            await session.commit()
            await session.refresh(loyalty)
        
        return {
            "total_points": loyalty.total_points,
            "current_points": loyalty.current_points,
            "spent_points": loyalty.spent_points,
            "level": loyalty.level.value
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting loyalty info: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Master Panel Endpoints
async def get_master_telegram_id(session: AsyncSession) -> int:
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


@app.get("/api/master/check")
async def check_master(
    telegram_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Проверить, является ли пользователь мастером"""
    try:
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            return {"is_master": False}
        
        # Получаем актуальный ID мастера
        master_id = await get_master_telegram_id(session)
        
        return {
            "is_master": user.telegram_id == master_id
        }
    except Exception as e:
        logger.error(f"Error checking master status: {e}")
        return {"is_master": False}


@app.post("/api/master/chat")
async def master_send_chat_message(
    telegram_id: int = Body(...),
    user_id: int = Body(...),
    message: str = Body(...),
    session: AsyncSession = Depends(get_db)
):
    """Мастер отправляет сообщение клиенту"""
    try:
        # Проверяем, является ли пользователь мастером
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        master = result.scalar_one_or_none()
        
        master_id = await get_master_telegram_id(session)
        if not master or master.telegram_id != master_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Получаем клиента
        result = await session.execute(
            select(User).filter(User.id == user_id)
        )
        client = result.scalar_one_or_none()
        
        if not client:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Создаем сообщение от мастера
        chat_message = ChatMessage(
            user_id=client.id,
            message=message,
            is_from_master=True
        )
        
        session.add(chat_message)
        await session.commit()
        await session.refresh(chat_message)
        
        return {
            "id": chat_message.id,
            "message": "Сообщение отправлено"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error sending master chat message: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/master/appointments")
async def get_master_appointments(
    telegram_id: int,
    date: Optional[str] = None,
    status: Optional[str] = None,
    session: AsyncSession = Depends(get_db)
):
    """Получить записи для мастера"""
    try:
        # Проверяем, является ли пользователь мастером
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        master = result.scalar_one_or_none()
        
        master_id = await get_master_telegram_id(session)
        if not master or master.telegram_id != master_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        query = select(Appointment).order_by(Appointment.appointment_date.desc())
        
        if date:
            date_obj = datetime.fromisoformat(date)
            query = query.filter(
                Appointment.appointment_date >= date_obj,
                Appointment.appointment_date < date_obj + timedelta(days=1)
            )
        
        if status:
            query = query.filter(Appointment.status == status)
        
        result = await session.execute(query)
        appointments = result.scalars().all()
        
        return [
            {
                "id": apt.id,
                "user_name": apt.user.first_name or "Аноним",
                "user_phone": apt.user.phone,
                "service_name": apt.service.name,
                "appointment_date": apt.appointment_date.isoformat(),
                "status": apt.status.value,
                "final_price": float(apt.final_price),
                "master_notes": apt.master_notes
            }
            for apt in appointments
        ]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting master appointments: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/master/appointments/{appointment_id}/confirm")
async def master_confirm_appointment(
    appointment_id: int,
    telegram_id: int = Body(...),
    session: AsyncSession = Depends(get_db)
):
    """Мастер подтверждает запись"""
    try:
        # Проверяем, является ли пользователь мастером
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        master = result.scalar_one_or_none()
        
        master_id = await get_master_telegram_id(session)
        if not master or master.telegram_id != master_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        appointment = await session.get(Appointment, appointment_id)
        if not appointment:
            raise HTTPException(status_code=404, detail="Appointment not found")
        
        appointment.status = AppointmentStatus.CONFIRMED
        await session.commit()
        await session.refresh(appointment)
        
        return {"message": "Запись подтверждена"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error confirming appointment: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/master/appointments/{appointment_id}/notes")
async def master_add_notes(
    appointment_id: int,
    telegram_id: int = Body(...),
    notes: str = Body(...),
    session: AsyncSession = Depends(get_db)
):
    """Мастер добавляет заметки к записи"""
    try:
        # Проверяем, является ли пользователь мастером
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        master = result.scalar_one_or_none()
        
        master_id = await get_master_telegram_id(session)
        if not master or master.telegram_id != master_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        appointment = await session.get(Appointment, appointment_id)
        if not appointment:
            raise HTTPException(status_code=404, detail="Appointment not found")
        
        appointment.master_notes = notes
        await session.commit()
        await session.refresh(appointment)
        
        return {"message": "Заметки сохранены"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding notes: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/master/appointments/{appointment_id}/complete")
async def master_complete_appointment(
    appointment_id: int,
    telegram_id: int = Body(...),
    session: AsyncSession = Depends(get_db)
):
    """Мастер завершает запись"""
    try:
        # Проверяем, является ли пользователь мастером
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        master = result.scalar_one_or_none()
        
        master_id = await get_master_telegram_id(session)
        if not master or master.telegram_id != master_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        appointment = await session.get(Appointment, appointment_id)
        if not appointment:
            raise HTTPException(status_code=404, detail="Appointment not found")
        
        appointment.status = AppointmentStatus.COMPLETED
        await session.commit()
        await session.refresh(appointment)
        
        # Начисляем баллы лояльности
        result = await session.execute(
            select(LoyaltyPoints).filter(LoyaltyPoints.user_id == appointment.user_id)
        )
        loyalty = result.scalar_one_or_none()
        
        if not loyalty:
            loyalty = LoyaltyPoints(user_id=appointment.user_id)
            session.add(loyalty)
        
        # Начисляем баллы (например, 10 баллов за посещение)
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
        
        return {"message": "Запись завершена, баллы лояльности начислены"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error completing appointment: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/master/chat/messages")
async def get_master_chat_messages(
    user_id: int,
    telegram_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Получить сообщения чата с конкретным клиентом (для мастера)"""
    try:
        # Проверяем, является ли пользователь мастером
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        master = result.scalar_one_or_none()
        
        master_id = await get_master_telegram_id(session)
        if not master or master.telegram_id != master_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        result = await session.execute(
            select(ChatMessage)
            .filter(ChatMessage.user_id == user_id)
            .order_by(ChatMessage.created_at.desc())
            .limit(100)
        )
        messages = result.scalars().all()
        
        # Отмечаем сообщения как прочитанные
        for msg in messages:
            if not msg.is_from_master and not msg.read:
                msg.read = True
                msg.read_at = datetime.now()
        
        await session.commit()
        
        return [
            {
                "id": msg.id,
                "message": msg.message,
                "is_from_master": msg.is_from_master,
                "created_at": msg.created_at.isoformat() if msg.created_at else None,
                "read": msg.read
            }
            for msg in reversed(messages)
        ]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting master chat messages: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/master/chat/unread")
async def get_unread_chat_messages(
    telegram_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Получить непрочитанные сообщения для мастера"""
    try:
        # Проверяем, является ли пользователь мастером
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        master = result.scalar_one_or_none()
        
        master_id = await get_master_telegram_id(session)
        if not master or master.telegram_id != master_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        result = await session.execute(
            select(ChatMessage)
            .filter(ChatMessage.is_from_master == False, ChatMessage.read == False)
            .order_by(ChatMessage.created_at.desc())
        )
        messages = result.scalars().all()
        
        return [
            {
                "id": msg.id,
                "user_id": msg.user_id,
                "user_name": msg.user.first_name or "Аноним",
                "message": msg.message,
                "created_at": msg.created_at.isoformat() if msg.created_at else None
            }
            for msg in messages
        ]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting unread messages: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Statistics Endpoints
@app.get("/api/statistics")
async def get_statistics(
    telegram_id: int = None,
    session: AsyncSession = Depends(get_db)
):
    """Получить расширенную статистику (для мастера)"""
    try:
        from sqlalchemy import func, and_
        from datetime import datetime, timedelta
        
        # Проверяем, является ли пользователь мастером
        if telegram_id:
            result = await session.execute(
                select(User).filter(User.telegram_id == telegram_id)
            )
            user = result.scalar_one_or_none()
            master_id = await get_master_telegram_id(session)
            if not user or user.telegram_id != master_id:
                raise HTTPException(status_code=403, detail="Access denied")
        
        # Статистика за последние 30 дней
        thirty_days_ago = datetime.now() - timedelta(days=30)
        
        # Всего записей
        total_appointments = await session.execute(
            select(func.count(Appointment.id))
        )
        total_apt = total_appointments.scalar() or 0
        
        # Записи за месяц
        monthly_appointments = await session.execute(
            select(func.count(Appointment.id))
            .filter(Appointment.created_at >= thirty_days_ago)
        )
        monthly_apt = monthly_appointments.scalar() or 0
        
        # Завершенные записи
        completed_appointments = await session.execute(
            select(func.count(Appointment.id))
            .filter(Appointment.status == AppointmentStatus.COMPLETED)
        )
        completed_apt = completed_appointments.scalar() or 0
        
        # Доходы
        total_revenue = await session.execute(
            select(func.sum(Appointment.final_price))
            .filter(Appointment.status == AppointmentStatus.COMPLETED)
        )
        total_rev = float(total_revenue.scalar() or 0)
        
        # Доходы за месяц
        monthly_revenue = await session.execute(
            select(func.sum(Appointment.final_price))
            .filter(
                Appointment.status == AppointmentStatus.COMPLETED,
                Appointment.created_at >= thirty_days_ago
            )
        )
        monthly_rev = float(monthly_revenue.scalar() or 0)
        
        # Средний рейтинг
        avg_rating = await session.execute(
            select(func.avg(Review.rating))
            .filter(Review.status == ReviewStatus.APPROVED)
        )
        avg_rat = float(avg_rating.scalar() or 0)
        
        # Всего клиентов
        total_clients = await session.execute(
            select(func.count(User.id))
        )
        total_cl = total_clients.scalar() or 0
        
        return {
            "total_appointments": total_apt,
            "monthly_appointments": monthly_apt,
            "completed_appointments": completed_apt,
            "total_revenue": total_rev,
            "monthly_revenue": monthly_rev,
            "average_rating": round(avg_rat, 2),
            "total_clients": total_cl
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/master/stats")
async def get_master_stats(
    telegram_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Получить расширенную статистику для мастера"""
    try:
        # Проверяем, является ли пользователь мастером
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()
        
        if not user or user.telegram_id != settings.MASTER_TELEGRAM_ID:
            raise HTTPException(status_code=403, detail="Access denied")
        
        from sqlalchemy import func, and_
        from datetime import datetime, timedelta
        
        # Статистика за последние 30 дней
        thirty_days_ago = datetime.now() - timedelta(days=30)
        seven_days_ago = datetime.now() - timedelta(days=7)
        
        # Всего записей
        total_appointments = await session.execute(
            select(func.count(Appointment.id))
        )
        total_apt = total_appointments.scalar() or 0
        
        # Записи за неделю
        weekly_appointments = await session.execute(
            select(func.count(Appointment.id))
            .filter(Appointment.created_at >= seven_days_ago)
        )
        weekly_apt = weekly_appointments.scalar() or 0
        
        # Записи за месяц
        monthly_appointments = await session.execute(
            select(func.count(Appointment.id))
            .filter(Appointment.created_at >= thirty_days_ago)
        )
        monthly_apt = monthly_appointments.scalar() or 0
        
        # Завершенные записи
        completed_appointments = await session.execute(
            select(func.count(Appointment.id))
            .filter(Appointment.status == AppointmentStatus.COMPLETED)
        )
        completed_apt = completed_appointments.scalar() or 0
        
        # Доходы
        total_revenue = await session.execute(
            select(func.sum(Appointment.final_price))
            .filter(Appointment.status == AppointmentStatus.COMPLETED)
        )
        total_rev = float(total_revenue.scalar() or 0)
        
        # Доходы за неделю
        weekly_revenue = await session.execute(
            select(func.sum(Appointment.final_price))
            .filter(
                Appointment.status == AppointmentStatus.COMPLETED,
                Appointment.created_at >= seven_days_ago
            )
        )
        weekly_rev = float(weekly_revenue.scalar() or 0)
        
        # Доходы за месяц
        monthly_revenue = await session.execute(
            select(func.sum(Appointment.final_price))
            .filter(
                Appointment.status == AppointmentStatus.COMPLETED,
                Appointment.created_at >= thirty_days_ago
            )
        )
        monthly_rev = float(monthly_revenue.scalar() or 0)
        
        # Средний рейтинг
        avg_rating = await session.execute(
            select(func.avg(Review.rating))
            .filter(Review.status == ReviewStatus.APPROVED)
        )
        avg_rat = float(avg_rating.scalar() or 0)
        
        # Всего клиентов
        total_clients = await session.execute(
            select(func.count(User.id))
        )
        total_cl = total_clients.scalar() or 0
        
        # Новые клиенты за месяц
        new_clients = await session.execute(
            select(func.count(User.id))
            .filter(User.created_at >= thirty_days_ago)
        )
        new_cl = new_clients.scalar() or 0
        
        # Популярные услуги
        popular_services = await session.execute(
            select(Service.name, func.count(Appointment.id).label('count'))
            .join(Appointment)
            .filter(Appointment.status == AppointmentStatus.COMPLETED)
            .group_by(Service.id, Service.name)
            .order_by(func.count(Appointment.id).desc())
            .limit(5)
        )
        popular = [{"name": row[0], "count": row[1]} for row in popular_services.all()]
        
        # Статистика по дням за последние 7 дней для графиков
        daily_stats = []
        for i in range(6, -1, -1):
            day_start = datetime.now() - timedelta(days=i)
            day_start = day_start.replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            
            day_appointments = await session.execute(
                select(func.count(Appointment.id))
                .filter(
                    Appointment.created_at >= day_start,
                    Appointment.created_at < day_end
                )
            )
            day_apt_count = day_appointments.scalar() or 0
            
            day_revenue = await session.execute(
                select(func.sum(Appointment.final_price))
                .filter(
                    Appointment.status == AppointmentStatus.COMPLETED,
                    Appointment.created_at >= day_start,
                    Appointment.created_at < day_end
                )
            )
            day_rev = float(day_revenue.scalar() or 0)
            
            daily_stats.append({
                "date": day_start.strftime("%Y-%m-%d"),
                "date_label": day_start.strftime("%d.%m"),
                "appointments": day_apt_count,
                "revenue": day_rev
            })
        
        return {
            "total_appointments": total_apt,
            "weekly_appointments": weekly_apt,
            "monthly_appointments": monthly_apt,
            "completed_appointments": completed_apt,
            "total_revenue": total_rev,
            "weekly_revenue": weekly_rev,
            "monthly_revenue": monthly_rev,
            "average_rating": round(avg_rat, 2),
            "total_clients": total_cl,
            "new_clients": new_cl,
            "popular_services": popular,
            "daily_stats": daily_stats
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting master stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Portfolio Management Endpoints
@app.get("/api/master/portfolio")
async def get_master_portfolio(
    telegram_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Получить все работы портфолио (для мастера)"""
    try:
        # Проверяем, является ли пользователь мастером
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        master = result.scalar_one_or_none()
        
        master_id = await get_master_telegram_id(session)
        if not master or master.telegram_id != master_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        result = await session.execute(
            select(Portfolio)
            .order_by(Portfolio.display_order, Portfolio.created_at.desc())
        )
        portfolio_items = result.scalars().all()
        
        return [
            {
                "id": item.id,
                "title": item.title,
                "description": item.description,
                "photo_url": item.photo_url,
                "category": item.category,
                "is_active": item.is_active,
                "is_approved": item.is_approved,
                "display_order": item.display_order
            }
            for item in portfolio_items
        ]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting master portfolio: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/master/portfolio")
async def create_portfolio_item(
    telegram_id: int = Body(...),
    title: str = Body(...),
    description: Optional[str] = Body(None),
    photo_url: str = Body(...),
    category: Optional[str] = Body(None),
    display_order: int = Body(0),
    session: AsyncSession = Depends(get_db)
):
    """Создать работу в портфолио"""
    try:
        # Проверяем, является ли пользователь мастером
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        master = result.scalar_one_or_none()
        
        master_id = await get_master_telegram_id(session)
        if not master or master.telegram_id != master_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        portfolio_item = Portfolio(
            title=title,
            description=description,
            photo_url=photo_url,
            category=category,
            display_order=display_order,
            is_active=True,
            is_approved=True  # Мастер может сразу одобрять свои работы
        )
        
        session.add(portfolio_item)
        await session.commit()
        await session.refresh(portfolio_item)
        
        return {
            "id": portfolio_item.id,
            "message": "Работа добавлена в портфолио"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating portfolio item: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/master/portfolio/{item_id}")
async def delete_portfolio_item(
    item_id: int,
    telegram_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Удалить работу из портфолио"""
    try:
        # Проверяем, является ли пользователь мастером
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        master = result.scalar_one_or_none()
        
        master_id = await get_master_telegram_id(session)
        if not master or master.telegram_id != master_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        portfolio_item = await session.get(Portfolio, item_id)
        if not portfolio_item:
            raise HTTPException(status_code=404, detail="Portfolio item not found")
        
        await session.delete(portfolio_item)
        await session.commit()
        
        return {"message": "Работа удалена из портфолио"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting portfolio item: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=str(e))


# Promocode Management Endpoints
@app.get("/api/master/promocodes")
async def get_master_promocodes(
    telegram_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Получить все промокоды (для мастера)"""
    try:
        # Проверяем, является ли пользователь мастером
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        master = result.scalar_one_or_none()
        
        master_id = await get_master_telegram_id(session)
        if not master or master.telegram_id != master_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        result = await session.execute(
            select(PromoCode)
            .order_by(PromoCode.created_at.desc())
        )
        promocodes = result.scalars().all()
        
        return [
            {
                "id": promo.id,
                "code": promo.code,
                "description": promo.description,
                "discount_percent": promo.discount_percent,
                "discount_amount": promo.discount_amount,
                "max_uses": promo.max_uses,
                "used_count": promo.used_count,
                "min_purchase_amount": promo.min_purchase_amount,
                "valid_from": promo.valid_from.isoformat() if promo.valid_from else None,
                "valid_until": promo.valid_until.isoformat() if promo.valid_until else None,
                "is_active": promo.is_active
            }
            for promo in promocodes
        ]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting master promocodes: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/master/promocodes")
async def create_promocode(
    telegram_id: int = Body(...),
    code: str = Body(...),
    description: Optional[str] = Body(None),
    discount_percent: Optional[float] = Body(None),
    discount_amount: Optional[float] = Body(None),
    max_uses: Optional[int] = Body(None),
    min_purchase_amount: Optional[float] = Body(None),
    valid_from: Optional[str] = Body(None),
    valid_until: Optional[str] = Body(None),
    session: AsyncSession = Depends(get_db)
):
    """Создать промокод"""
    try:
        # Проверяем, является ли пользователь мастером
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        master = result.scalar_one_or_none()
        
        master_id = await get_master_telegram_id(session)
        if not master or master.telegram_id != master_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        if not discount_percent and not discount_amount:
            raise HTTPException(status_code=400, detail="Необходимо указать процент или сумму скидки")
        
        promocode = PromoCode(
            code=code.upper(),
            description=description,
            discount_percent=discount_percent,
            discount_amount=discount_amount,
            max_uses=max_uses,
            min_purchase_amount=min_purchase_amount,
            valid_from=datetime.fromisoformat(valid_from) if valid_from else None,
            valid_until=datetime.fromisoformat(valid_until) if valid_until else None,
            is_active=True
        )
        
        session.add(promocode)
        await session.commit()
        await session.refresh(promocode)
        
        return {
            "id": promocode.id,
            "message": "Промокод создан"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating promocode: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/master/promocodes/{promocode_id}/toggle")
async def toggle_promocode(
    promocode_id: int,
    telegram_id: int = Body(...),
    session: AsyncSession = Depends(get_db)
):
    """Активировать/деактивировать промокод"""
    try:
        # Проверяем, является ли пользователь мастером
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        master = result.scalar_one_or_none()
        
        master_id = await get_master_telegram_id(session)
        if not master or master.telegram_id != master_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        promocode = await session.get(PromoCode, promocode_id)
        if not promocode:
            raise HTTPException(status_code=404, detail="Promocode not found")
        
        promocode.is_active = not promocode.is_active
        await session.commit()
        await session.refresh(promocode)
        
        return {
            "is_active": promocode.is_active,
            "message": "Промокод " + ("активирован" if promocode.is_active else "деактивирован")
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error toggling promocode: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=str(e))


# Service Management Endpoints
@app.get("/api/master/services")
async def get_master_services(
    telegram_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Получить все услуги (для мастера)"""
    try:
        # Проверяем, является ли пользователь мастером
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        master = result.scalar_one_or_none()
        
        master_id = await get_master_telegram_id(session)
        if not master or master.telegram_id != master_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        result = await session.execute(
            select(Service)
            .order_by(Service.created_at.desc())
        )
        services = result.scalars().all()
        
        return [
            {
                "id": svc.id,
                "name": svc.name,
                "description": svc.description,
                "duration_minutes": svc.duration_minutes,
                "price": float(svc.price),
                "is_active": svc.is_active
            }
            for svc in services
        ]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting master services: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/master/services")
async def create_service(
    telegram_id: int = Body(...),
    name: str = Body(...),
    description: Optional[str] = Body(None),
    duration_minutes: int = Body(...),
    price: float = Body(...),
    is_active: bool = Body(True),
    session: AsyncSession = Depends(get_db)
):
    """Создать услугу"""
    try:
        # Проверяем, является ли пользователь мастером
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        master = result.scalar_one_or_none()
        
        master_id = await get_master_telegram_id(session)
        if not master or master.telegram_id != master_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        service = Service(
            name=name,
            description=description,
            duration_minutes=duration_minutes,
            price=price,
            is_active=is_active
        )
        
        session.add(service)
        await session.commit()
        await session.refresh(service)
        
        return {
            "id": service.id,
            "message": "Услуга создана"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating service: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/master/services/{service_id}")
async def update_service(
    service_id: int,
    telegram_id: int = Body(...),
    name: Optional[str] = Body(None),
    description: Optional[str] = Body(None),
    duration_minutes: Optional[int] = Body(None),
    price: Optional[float] = Body(None),
    is_active: Optional[bool] = Body(None),
    session: AsyncSession = Depends(get_db)
):
    """Обновить услугу"""
    try:
        # Проверяем, является ли пользователь мастером
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        master = result.scalar_one_or_none()
        
        master_id = await get_master_telegram_id(session)
        if not master or master.telegram_id != master_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        service = await session.get(Service, service_id)
        if not service:
            raise HTTPException(status_code=404, detail="Service not found")
        
        if name is not None:
            service.name = name
        if description is not None:
            service.description = description
        if duration_minutes is not None:
            service.duration_minutes = duration_minutes
        if price is not None:
            service.price = price
        if is_active is not None:
            service.is_active = is_active
        
        await session.commit()
        await session.refresh(service)
        
        return {
            "id": service.id,
            "message": "Услуга обновлена"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating service: {e}")
        await session.rollback()
        raise HTTPException(status_code=500, detail=str(e))


# Export Endpoints
@app.get("/api/master/export/appointments")
async def export_appointments(
    telegram_id: int,
    format: str = "csv",  # csv or excel
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    session: AsyncSession = Depends(get_db)
):
    """Экспорт записей в CSV/Excel"""
    try:
        # Проверяем, является ли пользователь мастером
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        master = result.scalar_one_or_none()
        
        master_id = await get_master_telegram_id(session)
        if not master or master.telegram_id != master_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        query = select(Appointment).order_by(Appointment.appointment_date.desc())
        
        if date_from:
            date_from_obj = datetime.fromisoformat(date_from)
            query = query.filter(Appointment.appointment_date >= date_from_obj)
        
        if date_to:
            date_to_obj = datetime.fromisoformat(date_to)
            query = query.filter(Appointment.appointment_date <= date_to_obj)
        
        result = await session.execute(query)
        appointments = result.scalars().all()
        
        if format == "csv":
            import csv
            import io
            
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Заголовки
            writer.writerow([
                "ID", "Дата записи", "Время", "Клиент", "Телефон", 
                "Услуга", "Статус", "Цена", "Заметки"
            ])
            
            # Данные
            for apt in appointments:
                writer.writerow([
                    apt.id,
                    apt.appointment_date.strftime("%d.%m.%Y"),
                    apt.appointment_date.strftime("%H:%M"),
                    apt.user.first_name or "Аноним",
                    apt.user.phone or "",
                    apt.service.name,
                    apt.status.value,
                    apt.final_price,
                    apt.master_notes or ""
                ])
            
            from fastapi.responses import Response
            return Response(
                content=output.getvalue(),
                media_type="text/csv",
                headers={
                    "Content-Disposition": f"attachment; filename=appointments_{datetime.now().strftime('%Y%m%d')}.csv"
                }
            )
        else:
            # Excel format
            try:
                import openpyxl
                from openpyxl import Workbook
                from fastapi.responses import Response
                import io
                
                wb = Workbook()
                ws = wb.active
                ws.title = "Записи"
                
                # Заголовки
                ws.append([
                    "ID", "Дата записи", "Время", "Клиент", "Телефон", 
                    "Услуга", "Статус", "Цена", "Заметки"
                ])
                
                # Данные
                for apt in appointments:
                    ws.append([
                        apt.id,
                        apt.appointment_date.strftime("%d.%m.%Y"),
                        apt.appointment_date.strftime("%H:%M"),
                        apt.user.first_name or "Аноним",
                        apt.user.phone or "",
                        apt.service.name,
                        apt.status.value,
                        apt.final_price,
                        apt.master_notes or ""
                    ])
                
                output = io.BytesIO()
                wb.save(output)
                output.seek(0)
                
                return Response(
                    content=output.getvalue(),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={
                        "Content-Disposition": f"attachment; filename=appointments_{datetime.now().strftime('%Y%m%d')}.xlsx"
                    }
                )
            except ImportError:
                raise HTTPException(
                    status_code=500, 
                    detail="Excel export requires openpyxl. Install it with: pip install openpyxl"
                )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting appointments: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/master/export/clients")
async def export_clients(
    telegram_id: int,
    format: str = "csv",
    session: AsyncSession = Depends(get_db)
):
    """Экспорт списка клиентов"""
    try:
        # Проверяем, является ли пользователь мастером
        result = await session.execute(
            select(User).filter(User.telegram_id == telegram_id)
        )
        master = result.scalar_one_or_none()
        
        master_id = await get_master_telegram_id(session)
        if not master or master.telegram_id != master_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        result = await session.execute(
            select(User).order_by(User.created_at.desc())
        )
        users = result.scalars().all()
        
        if format == "csv":
            import csv
            import io
            
            output = io.StringIO()
            writer = csv.writer(output)
            
            writer.writerow([
                "ID", "Telegram ID", "Имя", "Фамилия", "Телефон", 
                "Username", "Дата регистрации", "Всего записей"
            ])
            
            for user in users:
                appointments_count = await session.execute(
                    select(func.count(Appointment.id))
                    .filter(Appointment.user_id == user.id)
                )
                count = appointments_count.scalar() or 0
                
                writer.writerow([
                    user.id,
                    user.telegram_id,
                    user.first_name or "",
                    user.last_name or "",
                    user.phone or "",
                    user.username or "",
                    user.created_at.strftime("%d.%m.%Y %H:%M") if user.created_at else "",
                    count
                ])
            
            from fastapi.responses import Response
            return Response(
                content=output.getvalue(),
                media_type="text/csv",
                headers={
                    "Content-Disposition": f"attachment; filename=clients_{datetime.now().strftime('%Y%m%d')}.csv"
                }
            )
        else:
            raise HTTPException(status_code=400, detail="Only CSV format supported for clients export")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting clients: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

