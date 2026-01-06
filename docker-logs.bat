@echo off
chcp 65001 >nul
echo ========================================
echo   Логи Telegram Бота
echo ========================================
echo.
echo Нажмите Ctrl+C для выхода
echo.

docker-compose logs -f bot


