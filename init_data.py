"""
Инициализация начальных данных (услуги, рабочие часы)
"""
import asyncio
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from models import Service, WorkingHours
from database import AsyncSessionLocal, init_db

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def init_default_services(session: AsyncSession):
    """Инициализация услуг по умолчанию"""
    try:
        # Проверяем, есть ли уже услуги
        from sqlalchemy import select, func
        result = await session.execute(select(func.count(Service.id)))
        count = result.scalar()
        
        if count > 0:
            logger.info("Services already exist, skipping initialization")
            return
        
        # Создаем услуги
        services = [
            Service(
                name="Скоростное наращивание бровей",
                description="Единственный сертифицированный специалист по скоростному наращиванию в городе!",
                duration_minutes=60,
                price=2500.0,
                is_active=True
            ),
            Service(
                name="Коррекция бровей",
                description="Коррекция формы и цвета бровей",
                duration_minutes=30,
                price=800.0,
                is_active=True
            ),
            Service(
                name="Окрашивание бровей",
                description="Профессиональное окрашивание бровей",
                duration_minutes=45,
                price=1200.0,
                is_active=True
            ),
            Service(
                name="Комплекс: наращивание + окрашивание",
                description="Полный комплекс услуг",
                duration_minutes=90,
                price=3000.0,
                is_active=True
            ),
        ]
        
        for service in services:
            session.add(service)
        
        await session.commit()
        logger.info("Default services initialized")
    except Exception as e:
        logger.error(f"Error initializing services: {e}")
        await session.rollback()


async def init_working_hours(session: AsyncSession):
    """Инициализация рабочих часов"""
    try:
        from sqlalchemy import select, func
        result = await session.execute(select(func.count(WorkingHours.id)))
        count = result.scalar()
        
        if count > 0:
            logger.info("Working hours already exist, skipping initialization")
            return
        
        # Создаем рабочие часы (понедельник-воскресенье)
        working_hours = [
            WorkingHours(day_of_week=0, start_time="09:00", end_time="20:00", is_working=True),  # Понедельник
            WorkingHours(day_of_week=1, start_time="09:00", end_time="20:00", is_working=True),  # Вторник
            WorkingHours(day_of_week=2, start_time="09:00", end_time="20:00", is_working=True),  # Среда
            WorkingHours(day_of_week=3, start_time="09:00", end_time="20:00", is_working=True),  # Четверг
            WorkingHours(day_of_week=4, start_time="09:00", end_time="20:00", is_working=True),  # Пятница
            WorkingHours(day_of_week=5, start_time="10:00", end_time="18:00", is_working=True),  # Суббота
            WorkingHours(day_of_week=6, start_time="10:00", end_time="18:00", is_working=True),  # Воскресенье
        ]
        
        for wh in working_hours:
            session.add(wh)
        
        await session.commit()
        logger.info("Working hours initialized")
    except Exception as e:
        logger.error(f"Error initializing working hours: {e}")
        await session.rollback()


async def init_all():
    """Инициализация всех данных"""
    try:
        # Сначала создаем таблицы, если их нет
        logger.info("Initializing database tables...")
        await init_db()
        logger.info("Database tables initialized")
        
        # Затем заполняем начальными данными
        async with AsyncSessionLocal() as session:
            await init_default_services(session)
            await init_working_hours(session)
        
        logger.info("Initial data setup completed successfully!")
    except Exception as e:
        logger.error(f"Error during initialization: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(init_all())



