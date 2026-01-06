"""
Модели базы данных
"""
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Float, Text, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum
from database import Base


class AppointmentStatus(str, enum.Enum):
    """Статусы записи"""
    PENDING = "pending"  # Ожидает подтверждения
    CONFIRMED = "confirmed"  # Подтверждена
    COMPLETED = "completed"  # Завершена
    CANCELLED = "cancelled"  # Отменена
    NO_SHOW = "no_show"  # Не явился


class ReviewStatus(str, enum.Enum):
    """Статусы отзыва"""
    PENDING = "pending"  # Ожидает модерации
    APPROVED = "approved"  # Одобрен
    REJECTED = "rejected"  # Отклонен


class User(Base):
    """Пользователь (клиент)"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    telegram_id = Column(Integer, unique=True, nullable=False, index=True)
    username = Column(String(255), nullable=True)
    first_name = Column(String(255), nullable=True)
    last_name = Column(String(255), nullable=True)
    phone = Column(String(20), nullable=True)
    
    # Реферальная система
    referral_code = Column(String(50), unique=True, nullable=False, index=True)
    referred_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    referral_points = Column(Integer, default=0)  # Накопленные баллы
    
    # Настройки
    notifications_enabled = Column(Boolean, default=True)
    language = Column(String(5), default="ru")  # Язык интерфейса
    
    # Метаданные
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Связи
    appointments = relationship("Appointment", back_populates="user")
    reviews = relationship("Review", back_populates="user")
    discounts = relationship("Discount", back_populates="user")
    referrals = relationship("User", remote_side=[id], backref="referrer")
    subscriptions = relationship("Subscription")
    chat_messages = relationship("ChatMessage")
    loyalty_points = relationship("LoyaltyPoints", uselist=False)
    
    def __repr__(self):
        return f"<User {self.telegram_id} {self.first_name}>"


class Service(Base):
    """Услуга"""
    __tablename__ = "services"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    duration_minutes = Column(Integer, nullable=False)  # Длительность в минутах
    price = Column(Float, nullable=False)
    is_active = Column(Boolean, default=True)
    
    # Метаданные
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Связи
    appointments = relationship("Appointment", back_populates="service")
    
    def __repr__(self):
        return f"<Service {self.name}>"


class Appointment(Base):
    """Запись на прием"""
    __tablename__ = "appointments"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=False)
    
    appointment_date = Column(DateTime(timezone=True), nullable=False, index=True)
    status = Column(SQLEnum(AppointmentStatus), default=AppointmentStatus.PENDING, index=True)
    
    # Цена с учетом скидок
    original_price = Column(Float, nullable=False)
    discount_amount = Column(Float, default=0.0)
    final_price = Column(Float, nullable=False)
    
    # Заметки мастера
    master_notes = Column(Text, nullable=True)
    
    # Уведомления
    reminder_sent_24h = Column(Boolean, default=False)
    reminder_sent_2h = Column(Boolean, default=False)
    
    # Метаданные
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    cancelled_at = Column(DateTime(timezone=True), nullable=True)
    
    # Связи
    user = relationship("User", back_populates="appointments")
    service = relationship("Service", back_populates="appointments")
    review = relationship("Review", back_populates="appointment", uselist=False)
    
    def __repr__(self):
        return f"<Appointment {self.id} {self.appointment_date}>"


class Review(Base):
    """Отзыв"""
    __tablename__ = "reviews"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    appointment_id = Column(Integer, ForeignKey("appointments.id"), nullable=True, unique=True)
    
    rating = Column(Integer, nullable=False)  # 1-5
    text = Column(Text, nullable=True)
    photos = Column(Text, nullable=True)  # JSON массив URL фото
    
    status = Column(SQLEnum(ReviewStatus), default=ReviewStatus.PENDING, index=True)
    
    # Скидка за отзыв
    discount_applied = Column(Boolean, default=False)
    
    # Метаданные
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Связи
    user = relationship("User", back_populates="reviews")
    appointment = relationship("Appointment", back_populates="review")
    
    def __repr__(self):
        return f"<Review {self.id} rating={self.rating}>"


class Discount(Base):
    """Скидка клиента"""
    __tablename__ = "discounts"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    amount = Column(Float, nullable=False)  # Сумма скидки
    percent = Column(Float, nullable=True)  # Процент скидки
    
    # Источник скидки
    source = Column(String(50), nullable=False)  # "review", "referral", "promo"
    source_id = Column(Integer, nullable=True)  # ID источника (review_id, referral_id и т.д.)
    
    # Использование
    used = Column(Boolean, default=False)
    used_at = Column(DateTime(timezone=True), nullable=True)
    used_in_appointment_id = Column(Integer, ForeignKey("appointments.id"), nullable=True)
    
    # Срок действия
    expires_at = Column(DateTime(timezone=True), nullable=True)
    
    # Метаданные
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Связи
    user = relationship("User", back_populates="discounts")
    
    def __repr__(self):
        return f"<Discount {self.id} {self.amount}>"


class MasterNotification(Base):
    """Уведомления для мастера"""
    __tablename__ = "master_notifications"
    
    id = Column(Integer, primary_key=True, index=True)
    
    notification_type = Column(String(50), nullable=False, index=True)  # "new_appointment", "cancellation", "review", "reminder"
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    
    # Связанные данные
    related_id = Column(Integer, nullable=True)  # ID связанной записи/отзыва и т.д.
    related_type = Column(String(50), nullable=True)  # "appointment", "review", "user"
    
    # Статус
    read = Column(Boolean, default=False)
    read_at = Column(DateTime(timezone=True), nullable=True)
    
    # Метаданные
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<MasterNotification {self.id} {self.notification_type}>"


class MasterTip(Base):
    """Подсказки для мастера"""
    __tablename__ = "master_tips"
    
    id = Column(Integer, primary_key=True, index=True)
    
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    category = Column(String(50), nullable=True)  # "appointment", "client", "service", "general"
    
    # Приоритет показа
    priority = Column(Integer, default=0)  # Чем выше, тем важнее
    show_count = Column(Integer, default=0)  # Сколько раз показана
    
    # Активность
    is_active = Column(Boolean, default=True)
    
    # Метаданные
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<MasterTip {self.id} {self.title}>"


class WorkingHours(Base):
    """Рабочие часы мастера"""
    __tablename__ = "working_hours"
    
    id = Column(Integer, primary_key=True, index=True)
    
    day_of_week = Column(Integer, nullable=False)  # 0-6 (понедельник-воскресенье)
    start_time = Column(String(5), nullable=False)  # "09:00"
    end_time = Column(String(5), nullable=False)  # "20:00"
    is_working = Column(Boolean, default=True)
    
    # Метаданные
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<WorkingHours day={self.day_of_week} {self.start_time}-{self.end_time}>"


class Portfolio(Base):
    """Портфолио работ (галерея)"""
    __tablename__ = "portfolio"
    
    id = Column(Integer, primary_key=True, index=True)
    
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    photo_url = Column(String(500), nullable=False)  # URL фото
    category = Column(String(50), nullable=True)  # "brows", "eyelashes", "makeup" и т.д.
    
    # Статус
    is_active = Column(Boolean, default=True)
    is_approved = Column(Boolean, default=False)  # Модерация
    
    # Порядок отображения
    display_order = Column(Integer, default=0)
    
    # Метаданные
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<Portfolio {self.id} {self.title}>"


class Subscription(Base):
    """Абонемент (пакет услуг)"""
    __tablename__ = "subscriptions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=False)
    
    # Параметры абонемента
    total_sessions = Column(Integer, nullable=False)  # Всего сеансов в пакете
    used_sessions = Column(Integer, default=0)  # Использовано сеансов
    price = Column(Float, nullable=False)  # Цена абонемента
    
    # Срок действия
    expires_at = Column(DateTime(timezone=True), nullable=True)
    
    # Статус
    is_active = Column(Boolean, default=True)
    
    # Метаданные
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Связи
    user = relationship("User")
    service = relationship("Service")
    
    def __repr__(self):
        return f"<Subscription {self.id} {self.used_sessions}/{self.total_sessions}>"


class ChatMessage(Base):
    """Сообщения в чате с мастером"""
    __tablename__ = "chat_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Сообщение
    message = Column(Text, nullable=False)
    is_from_master = Column(Boolean, default=False)  # True если от мастера, False если от клиента
    
    # Статус
    read = Column(Boolean, default=False)
    read_at = Column(DateTime(timezone=True), nullable=True)
    
    # Метаданные
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Связи
    user = relationship("User")
    
    def __repr__(self):
        return f"<ChatMessage {self.id} from_master={self.is_from_master}>"


class PromoCode(Base):
    """Промокод"""
    __tablename__ = "promo_codes"
    
    id = Column(Integer, primary_key=True, index=True)
    
    code = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    
    # Скидка
    discount_percent = Column(Float, nullable=True)
    discount_amount = Column(Float, nullable=True)
    
    # Ограничения
    max_uses = Column(Integer, nullable=True)  # Максимум использований (None = без ограничений)
    used_count = Column(Integer, default=0)  # Количество использований
    min_purchase_amount = Column(Float, nullable=True)  # Минимальная сумма покупки
    
    # Срок действия
    valid_from = Column(DateTime(timezone=True), nullable=True)
    valid_until = Column(DateTime(timezone=True), nullable=True)
    
    # Статус
    is_active = Column(Boolean, default=True)
    
    # Метаданные
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<PromoCode {self.code}>"


class PromoCodeUsage(Base):
    """Использование промокода"""
    __tablename__ = "promo_code_usage"
    
    id = Column(Integer, primary_key=True, index=True)
    promo_code_id = Column(Integer, ForeignKey("promo_codes.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    appointment_id = Column(Integer, ForeignKey("appointments.id"), nullable=True)
    
    # Метаданные
    used_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Связи
    promo_code = relationship("PromoCode")
    user = relationship("User")
    
    def __repr__(self):
        return f"<PromoCodeUsage {self.id}>"


class LoyaltyLevel(str, enum.Enum):
    """Уровни лояльности"""
    BRONZE = "bronze"  # 0-4 посещений
    SILVER = "silver"  # 5-9 посещений
    GOLD = "gold"  # 10-19 посещений
    PLATINUM = "platinum"  # 20+ посещений


class LoyaltyPoints(Base):
    """Баллы лояльности"""
    __tablename__ = "loyalty_points"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)
    
    # Баллы
    total_points = Column(Integer, default=0)  # Всего накоплено
    current_points = Column(Integer, default=0)  # Текущий баланс
    spent_points = Column(Integer, default=0)  # Потрачено
    
    # Уровень
    level = Column(SQLEnum(LoyaltyLevel), default=LoyaltyLevel.BRONZE)
    
    # Метаданные
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Связи
    user = relationship("User")
    
    def __repr__(self):
        return f"<LoyaltyPoints {self.user_id} {self.current_points} points>"


class Language(str, enum.Enum):
    """Поддерживаемые языки"""
    RU = "ru"
    EN = "en"
    UK = "uk"


class SystemSettings(Base):
    """Системные настройки"""
    __tablename__ = "system_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(Text, nullable=True)
    
    # Метаданные
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    updated_by = Column(Integer, nullable=True)  # ID пользователя, который обновил
    
    def __repr__(self):
        return f"<SystemSettings {self.key}={self.value}>"



