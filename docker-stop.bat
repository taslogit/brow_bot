@echo off
chcp 65001 >nul
echo ========================================
echo   Остановка Telegram Бота
echo ========================================
echo.

docker-compose down

if %errorlevel% neq 0 (
    echo ❌ Ошибка при остановке сервисов
    pause
    exit /b 1
)

echo.
echo ✅ Все сервисы остановлены
echo.
echo 💡 Для полного удаления данных используйте:
echo    docker-compose down -v
echo.
pause


