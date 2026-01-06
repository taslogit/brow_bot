#!/bin/bash

echo "========================================"
echo "  Остановка Telegram Бота"
echo "========================================"
echo ""

docker-compose down

if [ $? -ne 0 ]; then
    echo "❌ Ошибка при остановке сервисов"
    exit 1
fi

echo ""
echo "✅ Все сервисы остановлены"
echo ""
echo "💡 Для полного удаления данных используйте:"
echo "   docker-compose down -v"
echo ""


