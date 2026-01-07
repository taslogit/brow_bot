# Handlers package
"""
Пакет обработчиков для Telegram бота
"""

from . import (
    common, appointments, services, reviews, referral, profile, master, faq, admin
)

__all__ = [
    'common',
    'appointments',
    'services',
    'reviews',
    'referral',
    'profile',
    'master',
    'faq',
    'admin'
]

