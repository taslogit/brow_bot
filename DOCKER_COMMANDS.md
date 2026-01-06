# 🐳 Шпаргалка по Docker командам

## 🚀 Основные команды

### Запуск проекта

```bash
# Windows
docker-start.bat

# Linux/Mac
./docker-start.sh

# Или напрямую через Docker Compose
docker-compose up -d
```

### Остановка проекта

```bash
# Windows
docker-stop.bat

# Linux/Mac
./docker-stop.sh

# Или напрямую
docker-compose down
```

### Просмотр логов

```bash
# Windows
docker-logs.bat

# Linux/Mac
./docker-logs.sh

# Или напрямую
docker-compose logs -f bot

# Последние 100 строк
docker-compose logs --tail=100 bot

# Логи всех сервисов
docker-compose logs -f
```

## 🔧 Управление

### Перезапуск бота

```bash
docker-compose restart bot
```

### Пересборка после изменения кода

```bash
docker-compose up -d --build bot
```

### Статус сервисов

```bash
docker-compose ps
```

### Инициализация данных

```bash
# Первый запуск или сброс данных
docker-compose run --rm init_data
```

## 🗄️ Работа с базой данных

### Подключение к PostgreSQL

```bash
docker-compose exec postgres psql -U postgres -d brow_bot
```

### Резервная копия

```bash
# Создать backup
docker-compose exec postgres pg_dump -U postgres brow_bot > backup.sql

# С датой в имени
docker-compose exec postgres pg_dump -U postgres brow_bot > backup_$(date +%Y%m%d_%H%M%S).sql
```

### Восстановление из backup

```bash
docker-compose exec -T postgres psql -U postgres brow_bot < backup.sql
```

### SQL команды

```bash
# Выполнить SQL команду
docker-compose exec postgres psql -U postgres -d brow_bot -c "SELECT * FROM users LIMIT 5;"

# Список таблиц
docker-compose exec postgres psql -U postgres -d brow_bot -c "\dt"
```

## 🧹 Очистка

### Остановить и удалить контейнеры (данные сохранятся)

```bash
docker-compose down
```

### Удалить всё включая данные

```bash
docker-compose down -v
```

### Очистить неиспользуемые образы

```bash
docker image prune -a
```

### Полная очистка Docker

```bash
# Осторожно! Удалит ВСЕ неиспользуемые ресурсы Docker
docker system prune -a --volumes
```

## 🔍 Диагностика

### Проверка состояния контейнеров

```bash
# Список запущенных контейнеров
docker-compose ps

# Детальная информация
docker ps

# Все контейнеры (включая остановленные)
docker ps -a
```

### Использование ресурсов

```bash
docker stats
```

### Проверка здоровья PostgreSQL

```bash
docker-compose exec postgres pg_isready -U postgres
```

### Проверка Redis

```bash
docker-compose exec redis redis-cli ping
# Должно вернуть: PONG
```

### Инспекция контейнера

```bash
docker inspect brow_bot
```

## 🛠️ Отладка

### Войти в контейнер бота

```bash
docker-compose exec bot /bin/bash

# Если bash не доступен
docker-compose exec bot /bin/sh
```

### Выполнить команду в контейнере

```bash
docker-compose exec bot python -c "print('Hello from container')"
```

### Просмотр переменных окружения

```bash
docker-compose exec bot env
```

### Просмотр файлов в контейнере

```bash
docker-compose exec bot ls -la
docker-compose exec bot cat bot.py
```

## 📊 Логи и мониторинг

### Логи определенного сервиса

```bash
# PostgreSQL
docker-compose logs -f postgres

# Redis
docker-compose logs -f redis

# Bot
docker-compose logs -f bot
```

### Логи за период

```bash
# Последние 50 строк
docker-compose logs --tail=50 bot

# С timestamp
docker-compose logs -t bot

# С конкретного времени
docker-compose logs --since 2024-01-01T10:00:00 bot
```

## 🔄 Обновление

### Обновить образы

```bash
docker-compose pull
```

### Пересобрать всё

```bash
docker-compose build --no-cache
docker-compose up -d
```

### Обновить только бота

```bash
docker-compose build --no-cache bot
docker-compose up -d bot
```

## 🌐 Сеть

### Список сетей

```bash
docker network ls
```

### Информация о сети проекта

```bash
docker network inspect brow_bot_default
```

## 💾 Volumes

### Список volumes

```bash
docker volume ls
```

### Информация о volume

```bash
docker volume inspect brow_bot_postgres_data
```

### Резервное копирование volume

```bash
docker run --rm -v brow_bot_postgres_data:/data -v $(pwd):/backup alpine tar czf /backup/postgres_backup.tar.gz /data
```

## 🐛 Решение проблем

### Контейнер не запускается

```bash
# Проверьте логи
docker-compose logs bot

# Проверьте зависимости
docker-compose up postgres redis
```

### Порт занят

```bash
# Найти процесс на порту 5432 (Windows)
netstat -ano | findstr :5432

# Linux/Mac
lsof -i :5432

# Измените порт в docker-compose.yml
```

### Проблемы с правами доступа (Linux)

```bash
# Исправить права на папку logs
sudo chown -R $USER:$USER logs/
```

### Очистить всё и начать заново

```bash
# Остановить и удалить всё
docker-compose down -v

# Удалить образы
docker rmi $(docker images -q brow_bot*)

# Пересобрать и запустить
docker-compose up -d --build

# Инициализировать данные
docker-compose run --rm init_data
```

## 📱 Production

### Запуск в production режиме

```bash
# Используйте отдельный compose файл
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### Ограничение ресурсов

```yaml
# В docker-compose.yml
services:
  bot:
    deploy:
      resources:
        limits:
          cpus: '0.5'
          memory: 512M
        reservations:
          cpus: '0.25'
          memory: 256M
```

### Автозапуск при перезагрузке

```yaml
# Уже настроено: restart: unless-stopped
```

## 🔐 Безопасность

### Просмотр секретов (НЕ делайте это в production!)

```bash
docker-compose config
```

### Использование Docker secrets (для Swarm)

```bash
echo "my_secret_token" | docker secret create bot_token -
```

## 📚 Полезные ссылки

- [Docker Documentation](https://docs.docker.com/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [PostgreSQL Docker Hub](https://hub.docker.com/_/postgres)
- [Redis Docker Hub](https://hub.docker.com/_/redis)

## 💡 Советы

1. **Всегда проверяйте логи** при проблемах: `docker-compose logs -f`
2. **Делайте backup БД** перед обновлениями
3. **Используйте `.dockerignore`** для ускорения сборки
4. **Ограничивайте ресурсы** в production
5. **Регулярно обновляйте образы** для безопасности

---

**Нужна помощь?** Проверьте [DOCKER_README.md](DOCKER_README.md) для подробной документации.


