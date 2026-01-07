"""
Хендлеры для администратора
"""
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from models import User, SystemSettings
from config import settings
import logging
import re

logger = logging.getLogger(__name__)

router = Router()


def is_admin(user_id: int) -> bool:
    """Проверка, является ли пользователь администратором"""
    # Админ - это текущий MASTER_TELEGRAM_ID из настроек
    return user_id == settings.MASTER_TELEGRAM_ID


async def get_master_username(session: AsyncSession) -> str:
    """Получить username мастера из настроек"""
    result = await session.execute(
        select(SystemSettings).filter(SystemSettings.key == "master_username")
    )
    setting = result.scalar_one_or_none()
    return setting.value if setting else None


async def set_master_username(session: AsyncSession, username: str, updated_by: int):
    """Установить username мастера"""
    result = await session.execute(
        select(SystemSettings).filter(SystemSettings.key == "master_username")
    )
    setting = result.scalar_one_or_none()
    
    if setting:
        setting.value = username
        setting.updated_by = updated_by
    else:
        setting = SystemSettings(
            key="master_username",
            value=username,
            updated_by=updated_by
        )
        session.add(setting)
    
    await session.commit()
    return setting


async def get_master_by_username(session: AsyncSession, username: str) -> User:
    """Получить пользователя по username"""
    # Убираем @ если есть
    username = username.lstrip('@')
    
    result = await session.execute(
        select(User).filter(User.username == username)
    )
    return result.scalar_one_or_none()


@router.message(Command("setmaster"))
async def set_master_command(message: Message, session: AsyncSession):
    """Установить мастера по username"""
    if not is_admin(message.from_user.id):
        await message.answer(
            "❌ <b>Доступ запрещен</b>\n\n"
            "Эта команда доступна только администратору.",
            parse_mode="HTML"
        )
        return
    
    # Извлекаем username из команды
    command_parts = message.text.split()
    if len(command_parts) < 2:
        await message.answer(
            "💕 <b>Дорогая,</b>\n\n"
            "Использование команды:\n"
            "<code>/setmaster @username</code>\n\n"
            "Пример:\n"
            "<code>/setmaster @catharsis_Sap</code>",
            parse_mode="HTML"
        )
        return
    
    username = command_parts[1].lstrip('@')
    
    try:
        # Ищем пользователя по username
        user = await get_master_by_username(session, username)
        
        if not user:
            await message.answer(
                f"❌ <b>Пользователь не найден</b>\n\n"
                f"Пользователь <code>@{username}</code> не найден в базе данных.\n\n"
                f"Убедитесь, что пользователь хотя бы раз запустил бота командой /start.",
                parse_mode="HTML"
            )
            return
        
        # Сохраняем username мастера
        await set_master_username(session, username, message.from_user.id)
        
        # Обновляем MASTER_TELEGRAM_ID в настройках (динамически)
        # Но лучше сохранить и telegram_id тоже
        result = await session.execute(
            select(SystemSettings).filter(SystemSettings.key == "master_telegram_id")
        )
        setting_id = result.scalar_one_or_none()
        
        if setting_id:
            setting_id.value = str(user.telegram_id)
            setting_id.updated_by = message.from_user.id
        else:
            setting_id = SystemSettings(
                key="master_telegram_id",
                value=str(user.telegram_id),
                updated_by=message.from_user.id
            )
            session.add(setting_id)
        
        await session.commit()
        
        await message.answer(
            f"✅ <b>Мастер установлен!</b>\n\n"
            f"💖 <b>Дорогая,</b>\n\n"
            f"Мастер успешно установлен:\n"
            f"👤 <b>Username:</b> @{username}\n"
            f"👤 <b>Имя:</b> {user.first_name or 'Не указано'}\n"
            f"🆔 <b>ID:</b> {user.telegram_id}\n\n"
            f"Теперь этот пользователь имеет доступ к панели мастера! 🌟",
            parse_mode="HTML"
        )
        
        # Уведомляем нового мастера
        try:
            await message.bot.send_message(
                chat_id=user.telegram_id,
                text=(
                    "💕 <b>Поздравляю!</b>\n\n"
                    "Тебе предоставлен доступ к панели мастера! ✨\n\n"
                    "Используй команду /master для доступа к панели управления.\n\n"
                    "Ты справишься со всем! Я в тебя верю! 🌟💖"
                ),
                parse_mode="HTML"
            )
        except Exception as e:
            logger.error(f"Error sending notification to new master: {e}")
        
    except Exception as e:
        logger.error(f"Error setting master: {e}")
        await session.rollback()
        await message.answer(
            f"❌ <b>Ошибка</b>\n\n"
            f"Не удалось установить мастера: {str(e)}",
            parse_mode="HTML"
        )


@router.message(Command("getmaster"))
async def get_master_command(message: Message, session: AsyncSession):
    """Получить информацию о текущем мастере"""
    if not is_admin(message.from_user.id):
        await message.answer(
            "❌ <b>Доступ запрещен</b>\n\n"
            "Эта команда доступна только администратору.",
            parse_mode="HTML"
        )
        return
    
    try:
        # Получаем username мастера
        master_username = await get_master_username(session)
        
        # Получаем telegram_id мастера
        result = await session.execute(
            select(SystemSettings).filter(SystemSettings.key == "master_telegram_id")
        )
        setting_id = result.scalar_one_or_none()
        master_id = int(setting_id.value) if setting_id and setting_id.value else settings.MASTER_TELEGRAM_ID
        
        if master_username:
            user = await get_master_by_username(session, master_username)
            if user:
                await message.answer(
                    f"👩‍💼 <b>Текущий мастер:</b>\n\n"
                    f"👤 <b>Username:</b> @{master_username}\n"
                    f"👤 <b>Имя:</b> {user.first_name or 'Не указано'}\n"
                    f"🆔 <b>ID:</b> {user.telegram_id}\n"
                    f"📅 <b>Зарегистрирован:</b> {user.created_at.strftime('%d.%m.%Y') if user.created_at else 'Неизвестно'}",
                    parse_mode="HTML"
                )
            else:
                await message.answer(
                    f"⚠️ <b>Мастер установлен, но пользователь не найден</b>\n\n"
                    f"Username: @{master_username}\n"
                    f"ID из настроек: {master_id}",
                    parse_mode="HTML"
                )
        else:
            await message.answer(
                f"ℹ️ <b>Мастер не установлен через команду</b>\n\n"
                f"Используется ID из настроек: {settings.MASTER_TELEGRAM_ID}\n\n"
                f"Используйте <code>/setmaster @username</code> для установки мастера по username.",
                parse_mode="HTML"
            )
    except Exception as e:
        logger.error(f"Error getting master info: {e}")
        await message.answer(
            f"❌ <b>Ошибка</b>\n\n"
            f"Не удалось получить информацию о мастере: {str(e)}",
            parse_mode="HTML"
        )

