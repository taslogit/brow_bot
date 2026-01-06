#!/bin/bash

echo "========================================"
echo "  Запуск Telegram Бота для Бровиста"
echo "========================================"
echo ""

# Проверка наличия Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker не установлен"
    echo ""
    echo "Установите Docker:"
    echo "https://docs.docker.com/get-docker/"
    exit 1
fi

# Проверка наличия Docker Compose
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose не установлен"
    echo ""
    echo "Установите Docker Compose:"
    echo "https://docs.docker.com/compose/install/"
    exit 1
fi

# Проверка наличия .env файла
if [ ! -f .env ]; then
    echo "⚠️  Файл .env не найден"
    echo ""
    echo "Создаю .env из шаблона..."
    
    cat > .env << 'EOF'
# Telegram Bot Configuration
BOT_TOKEN=your_bot_token_here
MASTER_TELEGRAM_ID=your_telegram_id_here

# Database Configuration (for Docker)
DATABASE_URL=postgresql+asyncpg://postgres:postgres@postgres:5432/brow_bot

# Redis Configuration (for Docker)
REDIS_URL=redis://redis:6379/0

# Bot Settings
BOT_USERNAME=
WORK_START_HOUR=9
WORK_END_HOUR=20
APPOINTMENT_DURATION_MINUTES=60

# Discounts
REFERRAL_DISCOUNT_PERCENT=10
REVIEW_DISCOUNT_PERCENT=10

# Notifications
NOTIFY_ON_NEW_APPOINTMENT=True
NOTIFY_ON_CANCELLATION=True
NOTIFY_ON_REVIEW=True
EOF
    
    echo ""
    echo "✅ Файл .env создан!"
    echo ""
    echo "⚠️  ВАЖНО: Отредактируйте .env и укажите:"
    echo "   - BOT_TOKEN (получите у @BotFather)"
    echo "   - MASTER_TELEGRAM_ID (получите у @userinfobot)"
    echo ""
    echo "После редактирования .env запустите этот скрипт снова"
    exit 0
fi

echo "🔍 Проверка настроек..."
if grep -q "BOT_TOKEN=your_bot_token_here" .env; then
    echo ""
    echo "❌ Ошибка: BOT_TOKEN не настроен в .env"
    echo ""
    echo "Откройте файл .env и укажите ваш токен от @BotFather"
    echo "Пример: BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz"
    exit 1
fi

if grep -q "MASTER_TELEGRAM_ID=your_telegram_id_here" .env; then
    echo ""
    echo "❌ Ошибка: MASTER_TELEGRAM_ID не настроен в .env"
    echo ""
    echo "Откройте файл .env и укажите ваш Telegram ID от @userinfobot"
    echo "Пример: MASTER_TELEGRAM_ID=123456789"
    exit 1
fi

echo "✅ Настройки в порядке"
echo ""

# Запуск Docker Compose
echo "🚀 Запуск сервисов..."
docker-compose up -d

if [ $? -ne 0 ]; then
    echo ""
    echo "❌ Ошибка при запуске Docker Compose"
    exit 1
fi

echo ""
echo "⏳ Ожидание запуска базы данных..."
sleep 10

echo ""
echo "📦 Инициализация данных (услуги, рабочие часы)..."
docker-compose --profile init run --rm init_data

if [ $? -ne 0 ]; then
    echo ""
    echo "⚠️  Возможно, данные уже были инициализированы ранее"
fi

echo ""
echo "========================================"
echo "✅ Бот успешно запущен!"
echo "========================================"
echo ""
echo "📊 Полезные команды:"
echo "  - Логи бота:           docker-compose logs -f bot"
echo "  - Остановить бота:     docker-compose down"
echo "  - Перезапустить бота:  docker-compose restart bot"
echo "  - Статус сервисов:     docker-compose ps"
echo ""
echo "📱 Откройте вашего бота в Telegram и отправьте /start"
echo ""


