@echo off
chcp 65001 >nul
echo ========================================
echo   Запуск Telegram Бота для Бровиста
echo ========================================
echo.

REM Проверка наличия Docker
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Docker не установлен или не запущен
    echo.
    echo Установите Docker Desktop:
    echo https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)

REM Проверка наличия .env файла
if not exist .env (
    echo ⚠️  Файл .env не найден
    echo.
    echo Создаю .env из шаблона...
    copy .env.docker .env >nul 2>&1
    if %errorlevel% neq 0 (
        echo.
        echo ❌ Не удалось создать .env файл
        echo Создайте файл .env вручную на основе примера в DOCKER_README.md
        pause
        exit /b 1
    )
    echo.
    echo ✅ Файл .env создан!
    echo.
    echo ⚠️  ВАЖНО: Отредактируйте .env и укажите:
    echo    - BOT_TOKEN (получите у @BotFather)
    echo    - MASTER_TELEGRAM_ID (получите у @userinfobot)
    echo.
    echo После редактирования .env запустите этот скрипт снова
    pause
    exit /b 0
)

echo 🔍 Проверка настроек...
findstr /C:"BOT_TOKEN=your_bot_token_here" .env >nul
if %errorlevel% equ 0 (
    echo.
    echo ❌ Ошибка: BOT_TOKEN не настроен в .env
    echo.
    echo Откройте файл .env и укажите ваш токен от @BotFather
    echo Пример: BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz
    pause
    exit /b 1
)

findstr /C:"MASTER_TELEGRAM_ID=your_telegram_id_here" .env >nul
if %errorlevel% equ 0 (
    echo.
    echo ❌ Ошибка: MASTER_TELEGRAM_ID не настроен в .env
    echo.
    echo Откройте файл .env и укажите ваш Telegram ID от @userinfobot
    echo Пример: MASTER_TELEGRAM_ID=123456789
    pause
    exit /b 1
)

echo ✅ Настройки в порядке
echo.

REM Запуск Docker Compose
echo 🚀 Запуск сервисов...
docker-compose up -d

if %errorlevel% neq 0 (
    echo.
    echo ❌ Ошибка при запуске Docker Compose
    pause
    exit /b 1
)

echo.
echo ⏳ Ожидание запуска базы данных...
timeout /t 10 /nobreak >nul

echo.
echo 📦 Инициализация данных (услуги, рабочие часы)...
docker-compose --profile init run --rm init_data

if %errorlevel% neq 0 (
    echo.
    echo ⚠️  Возможно, данные уже были инициализированы ранее
)

echo.
echo ========================================
echo ✅ Бот успешно запущен!
echo ========================================
echo.
echo 📊 Полезные команды:
echo   - Логи бота:           docker-compose logs -f bot
echo   - Остановить бота:     docker-compose down
echo   - Перезапустить бота:  docker-compose restart bot
echo   - Статус сервисов:     docker-compose ps
echo.
echo 📱 Откройте вашего бота в Telegram и отправьте /start
echo.
pause


