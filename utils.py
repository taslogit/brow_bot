"""
Утилиты
"""
import secrets
import string
from datetime import datetime, timedelta
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from models import WorkingHours, Appointment, Service
from config import settings


def generate_referral_code(length: int = 8) -> str:
    """Генерация реферального кода"""
    alphabet = string.ascii_uppercase + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


async def get_available_times(
    session: AsyncSession,
    date: datetime,
    service_duration: int
) -> List[str]:
    """Получение доступного времени для записи"""
    from sqlalchemy import select
    
    # Получаем рабочие часы для дня недели
    day_of_week = date.weekday()
    result = await session.execute(
        select(WorkingHours).filter(
            WorkingHours.day_of_week == day_of_week,
            WorkingHours.is_working == True
        )
    )
    working_hours = result.scalar_one_or_none()
    
    if not working_hours:
        return []
    
    # Парсим время начала и конца
    start_hour, start_min = map(int, working_hours.start_time.split(':'))
    end_hour, end_min = map(int, working_hours.end_time.split(':'))
    
    start_time = datetime.combine(date.date(), datetime.min.time().replace(hour=start_hour, minute=start_min))
    end_time = datetime.combine(date.date(), datetime.min.time().replace(hour=end_hour, minute=end_min))
    
    # Получаем существующие записи на этот день
    day_start = datetime.combine(date.date(), datetime.min.time())
    day_end = day_start + timedelta(days=1)
    
    from models import AppointmentStatus
    result = await session.execute(
        select(Appointment).filter(
            Appointment.appointment_date >= day_start,
            Appointment.appointment_date < day_end,
            Appointment.status.in_([AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED])
        )
    )
    existing_appointments = result.scalars().all()
    
    # Формируем список занятых слотов
    busy_slots = []
    for apt in existing_appointments:
        apt_start = apt.appointment_date
        apt_end = apt_start + timedelta(minutes=apt.service.duration_minutes)
        busy_slots.append((apt_start, apt_end))
    
    # Генерируем доступные слоты
    available_times = []
    current_time = start_time
    
    while current_time + timedelta(minutes=service_duration) <= end_time:
        # Проверяем, не пересекается ли слот с занятыми
        slot_start = current_time
        slot_end = slot_start + timedelta(minutes=service_duration)
        
        is_busy = False
        for busy_start, busy_end in busy_slots:
            if not (slot_end <= busy_start or slot_start >= busy_end):
                is_busy = True
                break
        
        if not is_busy:
            available_times.append(slot_start.strftime("%H:%M"))
        
        # Переходим к следующему слоту (каждые 30 минут)
        current_time += timedelta(minutes=30)
    
    return available_times


def format_appointment_info(appointment: Appointment) -> str:
    """Форматирование информации о записи"""
    status_emoji = {
        "pending": "⏳",
        "confirmed": "✅",
        "completed": "✔️",
        "cancelled": "❌",
        "no_show": "🚫"
    }.get(appointment.status.value, "❓")
    
    status_text = {
        "pending": "Ожидает подтверждения",
        "confirmed": "Подтверждена",
        "completed": "Завершена",
        "cancelled": "Отменена",
        "no_show": "Не явился"
    }.get(appointment.status.value, "Неизвестно")
    
    date_str = appointment.appointment_date.strftime("%d.%m.%Y в %H:%M")
    
    text = f"""
━━━━━━━━━━━━━━━━━━━━
{status_emoji} <b>ЗАПИСЬ #{appointment.id}</b>
━━━━━━━━━━━━━━━━━━━━

📅 <b>Дата и время:</b>
   {date_str}

💅 <b>Услуга:</b>
   {appointment.service.name}

⏱ <b>Длительность:</b>
   {appointment.service.duration_minutes} минут

💰 <b>Цена:</b>
   {appointment.final_price}₽
"""
    
    if appointment.discount_amount > 0:
        text += f"""
🎁 <b>Скидка:</b>
   {appointment.discount_amount}₽
"""
    
    text += f"""
📊 <b>Статус:</b>
   {status_text}
"""
    
    if appointment.master_notes:
        text += f"""
━━━━━━━━━━━━━━━━━━━━
📝 <b>Заметки мастера:</b>
━━━━━━━━━━━━━━━━━━━━
{appointment.master_notes}
"""
    
    return text


def format_user_info(user) -> str:
    """Форматирование информации о пользователе"""
    text = f"""
━━━━━━━━━━━━━━━━━━━━
👤 <b>ИНФОРМАЦИЯ О КЛИЕНТЕ</b>
━━━━━━━━━━━━━━━━━━━━

<b>Имя:</b>
   {user.first_name or 'Не указано'}

<b>Username:</b>
   @{user.username or 'не указан'}

<b>Реферальные баллы:</b>
   {user.referral_points} ⭐
"""
    
    if user.phone:
        text += f"""
<b>Телефон:</b>
   {user.phone}
"""
    
    return text



