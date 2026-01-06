#!/bin/bash

# Скрипт для автоматического деплоя на VPS
# Использование: ./deploy.sh

set -e

echo "🚀 Начинаем деплой Brow Bot..."

# Цвета для вывода
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Проверка, что мы в правильной директории
if [ ! -f "docker-compose.yml" ]; then
    echo -e "${RED}Ошибка: docker-compose.yml не найден. Запустите скрипт из корня проекта.${NC}"
    exit 1
fi

# Проверка .env файла
if [ ! -f ".env" ]; then
    echo -e "${YELLOW}Предупреждение: .env файл не найден. Создаю из env.example...${NC}"
    cp env.example .env
    echo -e "${YELLOW}Пожалуйста, отредактируйте .env файл перед продолжением!${NC}"
    exit 1
fi

# Остановка старых контейнеров
echo -e "${GREEN}Останавливаем старые контейнеры...${NC}"
docker-compose down

# Обновление кода (если используется Git)
if [ -d ".git" ]; then
    echo -e "${GREEN}Обновляем код из Git...${NC}"
    git pull
fi

# Пересборка образов
echo -e "${GREEN}Пересобираем Docker образы...${NC}"
docker-compose build --no-cache

# Запуск сервисов
echo -e "${GREEN}Запускаем сервисы...${NC}"
docker-compose up -d

# Ожидание запуска
echo -e "${GREEN}Ожидаем запуска сервисов...${NC}"
sleep 10

# Проверка статуса
echo -e "${GREEN}Проверяем статус сервисов...${NC}"
docker-compose ps

# Показываем логи
echo -e "${GREEN}Последние логи:${NC}"
docker-compose logs --tail=50

echo -e "${GREEN}✅ Деплой завершен!${NC}"
echo -e "${YELLOW}Проверьте логи: docker-compose logs -f${NC}"
echo -e "${YELLOW}Проверьте статус: docker-compose ps${NC}"

