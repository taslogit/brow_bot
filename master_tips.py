"""
Система подсказок для мастера
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional, List
from models import MasterTip, Appointment
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class MasterTipsService:
    """Сервис подсказок для мастера"""
    
    # Предустановленные подсказки
    DEFAULT_TIPS = [
        {
            "title": "💡 Первая запись клиента",
            "content": "При первой записи клиента обязательно уточните его предпочтения по форме и цвету бровей. Сохраните эти данные в заметках к записи.",
            "category": "client",
            "priority": 5
        },
        {
            "title": "⏰ Напоминания клиентам",
            "content": "Не забудьте отправить напоминания клиентам за 24 часа и за 2 часа до записи. Это снизит количество неявок.",
            "category": "appointment",
            "priority": 4
        },
        {
            "title": "⭐ Просите отзывы",
            "content": "После завершения сеанса обязательно попросите клиента оставить отзыв. За отзыв клиент получает скидку 10% на следующий визит!",
            "category": "service",
            "priority": 4
        },
        {
            "title": "🎁 Реферальная программа",
            "content": "Напоминайте клиентам о реферальной программе. За каждого приглашенного друга они получают скидку, а вы - новых клиентов!",
            "category": "general",
            "priority": 3
        },
        {
            "title": "📝 Заметки к записи",
            "content": "Добавляйте заметки к записям: предпочтения клиента, особенности, результаты предыдущих визитов. Это поможет лучше подготовиться к сеансу.",
            "category": "appointment",
            "priority": 3
        },
        {
            "title": "📊 Анализируйте статистику",
            "content": "Регулярно просматривайте статистику: популярные услуги, время записи, средний чек. Это поможет оптимизировать работу.",
            "category": "general",
            "priority": 2
        },
        {
            "title": "🔄 Отмены записей",
            "content": "Если клиент отменил запись, попробуйте предложить альтернативное время. Многие клиенты ценят гибкость.",
            "category": "appointment",
            "priority": 2
        },
        {
            "title": "💬 Общение с клиентами",
            "content": "Поддерживайте дружелюбное общение с клиентами через бота. Быстрые ответы повышают лояльность.",
            "category": "client",
            "priority": 2
        }
    ]
    
    async def initialize_default_tips(self, session: AsyncSession):
        """Инициализация подсказок по умолчанию"""
        try:
            # Проверяем, есть ли уже подсказки
            result = await session.execute(select(func.count(MasterTip.id)))
            count = result.scalar()
            
            if count == 0:
                for tip_data in self.DEFAULT_TIPS:
                    tip = MasterTip(**tip_data)
                    session.add(tip)
                await session.commit()
                logger.info("Default tips initialized")
        except Exception as e:
            logger.error(f"Error initializing default tips: {e}")
            await session.rollback()
    
    async def get_tip_by_context(
        self,
        session: AsyncSession,
        context: str,
        appointment: Optional[Appointment] = None
    ) -> Optional[MasterTip]:
        """Получение подсказки по контексту"""
        try:
            # Определяем категорию по контексту
            category = None
            if "appointment" in context.lower() or "запись" in context.lower():
                category = "appointment"
            elif "client" in context.lower() or "клиент" in context.lower():
                category = "client"
            elif "review" in context.lower() or "отзыв" in context.lower():
                category = "service"
            
            # Если есть запись, можем дать более специфичную подсказку
            if appointment and appointment.status.value == "pending":
                # Первая запись клиента
                user_appointments = await session.execute(
                    select(func.count(Appointment.id))
                    .filter(Appointment.user_id == appointment.user_id)
                )
                count = user_appointments.scalar()
                
                if count == 1:
                    result = await session.execute(
                        select(MasterTip)
                        .filter(
                            MasterTip.category == "client",
                            MasterTip.is_active == True
                        )
                        .order_by(MasterTip.priority.desc())
                        .limit(1)
                    )
                    tip = result.scalar_one_or_none()
                    if tip:
                        tip.show_count += 1
                        await session.commit()
                        return tip
            
            # Ищем подсказку по категории
            if category:
                result = await session.execute(
                    select(MasterTip)
                    .filter(
                        MasterTip.category == category,
                        MasterTip.is_active == True
                    )
                    .order_by(MasterTip.priority.desc(), MasterTip.show_count.asc())
                    .limit(1)
                )
                tip = result.scalar_one_or_none()
                if tip:
                    tip.show_count += 1
                    await session.commit()
                    return tip
            
            # Возвращаем общую подсказку
            result = await session.execute(
                select(MasterTip)
                .filter(MasterTip.is_active == True)
                .order_by(MasterTip.priority.desc(), MasterTip.show_count.asc())
                .limit(1)
            )
            tip = result.scalar_one_or_none()
            if tip:
                tip.show_count += 1
                await session.commit()
                return tip
            
            return None
        except Exception as e:
            logger.error(f"Error getting tip by context: {e}")
            return None
    
    async def get_all_tips(
        self,
        session: AsyncSession,
        category: Optional[str] = None
    ) -> List[MasterTip]:
        """Получение всех подсказок"""
        try:
            query = select(MasterTip).filter(MasterTip.is_active == True)
            
            if category:
                query = query.filter(MasterTip.category == category)
            
            query = query.order_by(MasterTip.priority.desc(), MasterTip.created_at.desc())
            
            result = await session.execute(query)
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting all tips: {e}")
            return []
    
    async def create_tip(
        self,
        session: AsyncSession,
        title: str,
        content: str,
        category: Optional[str] = None,
        priority: int = 0
    ) -> MasterTip:
        """Создание новой подсказки"""
        try:
            tip = MasterTip(
                title=title,
                content=content,
                category=category,
                priority=priority
            )
            session.add(tip)
            await session.commit()
            await session.refresh(tip)
            return tip
        except Exception as e:
            logger.error(f"Error creating tip: {e}")
            await session.rollback()
            raise
    
    async def format_tip_message(self, tip: MasterTip) -> str:
        """Форматирование сообщения с подсказкой"""
        return f"""
{tip.title}

{tip.content}

📌 Категория: {tip.category or 'Общее'}
⭐ Приоритет: {tip.priority}
"""



