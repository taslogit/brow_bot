"""
Клавиатуры для бота
"""
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from typing import Optional, List
from datetime import datetime, timedelta


def get_main_menu_keyboard(web_app_url: str = None) -> ReplyKeyboardMarkup:
    """Главное меню"""
    from aiogram.types import WebAppInfo
    
    builder = ReplyKeyboardBuilder()
    
    # WebApp кнопка
    if web_app_url:
        builder.add(
            KeyboardButton(
                text="🌐 Открыть приложение",
                web_app=WebAppInfo(url=web_app_url)
            )
        )
    
    builder.add(
        KeyboardButton(text="📅 Записаться на прием"),
        KeyboardButton(text="📋 Мои записи"),
        KeyboardButton(text="💅 Услуги и цены"),
        KeyboardButton(text="⭐ Отзывы"),
        KeyboardButton(text="👤 Профиль"),
        KeyboardButton(text="🎁 Реферальная программа"),
        KeyboardButton(text="❓ Помощь")
    )
    builder.adjust(1, 2, 2, 2, 1)
    return builder.as_markup(resize_keyboard=True)


def get_services_keyboard(services: List) -> InlineKeyboardMarkup:
    """Клавиатура выбора услуги"""
    builder = InlineKeyboardBuilder()
    for service in services:
        builder.add(InlineKeyboardButton(
            text=f"{service.name} - {service.price}₽ ({service.duration_minutes} мин)",
            callback_data=f"service_{service.id}"
        ))
    builder.add(InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_main"))
    builder.adjust(1)
    return builder.as_markup()


def get_date_keyboard(start_date: datetime = None) -> InlineKeyboardMarkup:
    """Клавиатура выбора даты (следующие 14 дней)"""
    if start_date is None:
        start_date = datetime.now()
    
    builder = InlineKeyboardBuilder()
    
    # Показываем следующие 14 дней
    for i in range(14):
        date = start_date + timedelta(days=i)
        if date.date() >= datetime.now().date():
            day_name = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"][date.weekday()]
            builder.add(InlineKeyboardButton(
                text=f"{date.strftime('%d.%m')} {day_name}",
                callback_data=f"date_{date.strftime('%Y-%m-%d')}"
            ))
    
    builder.add(InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_services"))
    builder.adjust(2)
    return builder.as_markup()


def get_time_keyboard(date: datetime, available_times: List[str]) -> InlineKeyboardMarkup:
    """Клавиатура выбора времени"""
    builder = InlineKeyboardBuilder()
    
    for time in available_times:
        builder.add(InlineKeyboardButton(
            text=time,
            callback_data=f"time_{time}"
        ))
    
    builder.add(InlineKeyboardButton(text="◀️ Назад к датам", callback_data="back_to_dates"))
    builder.adjust(3)
    return builder.as_markup()


def get_confirm_appointment_keyboard(appointment_id: Optional[int] = None) -> InlineKeyboardMarkup:
    """Клавиатура подтверждения записи"""
    builder = InlineKeyboardBuilder()
    if appointment_id:
        builder.add(InlineKeyboardButton(
            text="✅ Подтвердить",
            callback_data=f"confirm_appointment_{appointment_id}"
        ))
    builder.add(InlineKeyboardButton(
        text="❌ Отменить",
        callback_data="cancel_appointment"
    ))
    builder.adjust(1)
    return builder.as_markup()


def get_my_appointments_keyboard(appointments: List) -> InlineKeyboardMarkup:
    """Клавиатура с записями пользователя"""
    builder = InlineKeyboardBuilder()
    
    for apt in appointments:
        date_str = apt.appointment_date.strftime("%d.%m %H:%M")
        status_emoji = {
            "pending": "⏳",
            "confirmed": "✅",
            "completed": "✔️",
            "cancelled": "❌"
        }.get(apt.status.value, "❓")
        
        builder.add(InlineKeyboardButton(
            text=f"{status_emoji} {date_str} - {apt.service.name}",
            callback_data=f"appointment_{apt.id}"
        ))
    
    builder.add(InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_main"))
    builder.adjust(1)
    return builder.as_markup()


def get_appointment_actions_keyboard(appointment_id: int, can_cancel: bool = True) -> InlineKeyboardMarkup:
    """Действия с записью"""
    builder = InlineKeyboardBuilder()
    
    if can_cancel:
        builder.add(InlineKeyboardButton(
            text="❌ Отменить запись",
            callback_data=f"cancel_appointment_{appointment_id}"
        ))
    
    builder.add(InlineKeyboardButton(
        text="📝 Оставить отзыв",
        callback_data=f"review_{appointment_id}"
    ))
    
    builder.add(InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_appointments"))
    builder.adjust(1)
    return builder.as_markup()


def get_review_rating_keyboard(appointment_id: int) -> InlineKeyboardMarkup:
    """Клавиатура оценки отзыва"""
    builder = InlineKeyboardBuilder()
    
    for rating in range(1, 6):
        builder.add(InlineKeyboardButton(
            text="⭐" * rating,
            callback_data=f"rating_{appointment_id}_{rating}"
        ))
    
    builder.add(InlineKeyboardButton(text="◀️ Отмена", callback_data="cancel_review"))
    builder.adjust(1)
    return builder.as_markup()


def get_referral_keyboard(user_id: int, referral_code: str) -> InlineKeyboardMarkup:
    """Клавиатура реферальной программы"""
    builder = InlineKeyboardBuilder()
    
    builder.add(InlineKeyboardButton(
        text="📋 Скопировать ссылку",
        callback_data=f"copy_referral_{referral_code}"
    ))
    
    builder.add(InlineKeyboardButton(
        text="👥 Мои рефералы",
        callback_data=f"my_referrals_{user_id}"
    ))
    
    builder.add(InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_main"))
    builder.adjust(1)
    return builder.as_markup()


def get_master_menu_keyboard() -> InlineKeyboardMarkup:
    """Меню для мастера"""
    builder = InlineKeyboardBuilder()
    
    builder.add(InlineKeyboardButton(
        text="📅 Записи на сегодня",
        callback_data="master_today_appointments"
    ))
    builder.add(InlineKeyboardButton(
        text="📅 Все записи",
        callback_data="master_all_appointments"
    ))
    builder.add(InlineKeyboardButton(
        text="💅 Управление услугами",
        callback_data="master_services"
    ))
    builder.add(InlineKeyboardButton(
        text="⭐ Модерация отзывов",
        callback_data="master_reviews"
    ))
    builder.add(InlineKeyboardButton(
        text="📊 Статистика",
        callback_data="master_stats"
    ))
    builder.add(InlineKeyboardButton(
        text="💡 Подсказки",
        callback_data="master_tips"
    ))
    builder.add(InlineKeyboardButton(
        text="⚙️ Настройки",
        callback_data="master_settings"
    ))
    
    builder.adjust(2, 2, 2, 1)
    return builder.as_markup()


def get_master_appointment_actions_keyboard(appointment_id: int) -> InlineKeyboardMarkup:
    """Действия мастера с записью"""
    builder = InlineKeyboardBuilder()
    
    builder.add(InlineKeyboardButton(
        text="✅ Подтвердить",
        callback_data=f"master_confirm_{appointment_id}"
    ))
    builder.add(InlineKeyboardButton(
        text="✅ Завершить",
        callback_data=f"master_complete_{appointment_id}"
    ))
    builder.add(InlineKeyboardButton(
        text="📝 Заметки",
        callback_data=f"master_notes_{appointment_id}"
    ))
    builder.add(InlineKeyboardButton(
        text="❌ Отменить",
        callback_data=f"master_cancel_{appointment_id}"
    ))
    builder.add(InlineKeyboardButton(text="◀️ Назад", callback_data="master_back"))
    builder.adjust(2, 2, 1)
    return builder.as_markup()


def get_review_moderation_keyboard(review_id: int) -> InlineKeyboardMarkup:
    """Модерация отзыва"""
    builder = InlineKeyboardBuilder()
    
    builder.add(InlineKeyboardButton(
        text="✅ Одобрить",
        callback_data=f"approve_review_{review_id}"
    ))
    builder.add(InlineKeyboardButton(
        text="❌ Отклонить",
        callback_data=f"reject_review_{review_id}"
    ))
    builder.add(InlineKeyboardButton(text="◀️ Назад", callback_data="master_back"))
    builder.adjust(2, 1)
    return builder.as_markup()



