#!/bin/bash

# Скрипт для запуска бота и веб-приложения на Railway
# Railway автоматически запустит этот скрипт если он указан в startCommand

# Запускаем веб-приложение в фоне
uvicorn webapp:app --host 0.0.0.0 --port ${PORT:-8000} &

# Сохраняем PID веб-приложения
WEBAPP_PID=$!

# Запускаем бота
python run.py

# Если бот упал, убиваем веб-приложение
kill $WEBAPP_PID

