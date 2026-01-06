# Быстрый старт с Docker

## Предварительные требования

- Docker и Docker Compose установлены на вашем компьютере
- Файл `.env` создан на основе `env.example`

## Шаги для запуска

### 1. Создайте файл `.env`

```bash
cp env.example .env
```

Отредактируйте `.env` и укажите:
- `BOT_TOKEN` - токен бота от @BotFather
- `MASTER_TELEGRAM_ID` - ваш Telegram ID (получите у @userinfobot)

### 2. Запустите проект

```bash
# Сборка и запуск всех сервисов
docker-compose up -d

# Просмотр логов
docker-compose logs -f bot

# Или используйте готовые скрипты:
# Windows:
docker-start.bat

# Linux/Mac:
./docker-start.sh
```

### 3. Инициализация начальных данных (опционально)

Если нужно заполнить базу данных начальными данными (услуги, рабочие часы):

```bash
docker-compose --profile init run --rm init_data
```

### 4. Остановка проекта

```bash
docker-compose down

# Или используйте скрипты:
# Windows:
docker-stop.bat

# Linux/Mac:
./docker-stop.sh
```

## Полезные команды

```bash
# Просмотр статуса контейнеров
docker-compose ps

# Просмотр логов конкретного сервиса
docker-compose logs -f bot
docker-compose logs -f postgres
docker-compose logs -f redis

# Перезапуск бота
docker-compose restart bot

# Пересборка образа бота
docker-compose build bot
docker-compose up -d bot

# Остановка и удаление всех контейнеров и volumes
docker-compose down -v
```

## Структура сервисов

- **postgres** - База данных PostgreSQL (порт 5432)
- **redis** - Кеш Redis (порт 6379)
- **bot** - Telegram бот
- **init_data** - Сервис для инициализации данных (запускается отдельно)

## Проверка работы

После запуска проверьте логи:

```bash
docker-compose logs bot
```

Вы должны увидеть сообщение о успешном запуске бота.

## Решение проблем

### Бот не запускается

1. Проверьте, что файл `.env` существует и содержит правильные значения
2. Проверьте логи: `docker-compose logs bot`
3. Убедитесь, что база данных готова: `docker-compose logs postgres`

### Ошибки подключения к базе данных

1. Убедитесь, что сервис `postgres` запущен: `docker-compose ps`
2. Проверьте, что в `.env` указан правильный `DATABASE_URL` для Docker

### Нужно очистить все данные

```bash
docker-compose down -v
```

Это удалит все контейнеры и volumes (включая данные БД).

