# 🐳 Запуск проекта в Docker

Эта инструкция поможет вам быстро запустить Telegram бота для бровиста в Docker.

## 📋 Предварительные требования

- [Docker](https://docs.docker.com/get-docker/) (версия 20.10+)
- [Docker Compose](https://docs.docker.com/compose/install/) (версия 2.0+)
- Telegram Bot Token (получить у [@BotFather](https://t.me/BotFather))
- Ваш Telegram ID (получить у [@userinfobot](https://t.me/userinfobot))

## 🚀 Быстрый старт

### 1. Клонируйте проект (если еще не сделали)

```bash
git clone <your-repo-url>
cd brow_bot
```

### 2. Настройте переменные окружения

Создайте файл `.env` на основе `.env.example`:

```bash
cp .env.example .env
```

Отредактируйте `.env` и укажите ваши данные:

```env
BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz  # Ваш токен от BotFather
MASTER_TELEGRAM_ID=123456789                      # Ваш Telegram ID
```

### 3. Запустите проект

```bash
# Сборка и запуск всех сервисов
docker-compose up -d

# Инициализация данных (услуги, рабочие часы)
docker-compose run --rm init_data

# Проверка логов
docker-compose logs -f bot
```

## 📦 Что включено в Docker Compose

- **PostgreSQL** - база данных для хранения записей, пользователей и т.д.
- **Redis** - кеш и очереди
- **Bot** - сам Telegram бот

## 🛠 Основные команды

### Управление контейнерами

```bash
# Запустить все сервисы
docker-compose up -d

# Остановить все сервисы
docker-compose down

# Перезапустить бота
docker-compose restart bot

# Просмотр логов
docker-compose logs -f bot

# Просмотр статуса сервисов
docker-compose ps
```

### Работа с базой данных

```bash
# Подключиться к PostgreSQL
docker-compose exec postgres psql -U postgres -d brow_bot

# Создать резервную копию БД
docker-compose exec postgres pg_dump -U postgres brow_bot > backup.sql

# Восстановить БД из резервной копии
docker-compose exec -T postgres psql -U postgres brow_bot < backup.sql
```

### Инициализация и обновление

```bash
# Инициализация данных (услуги, рабочие часы)
docker-compose run --rm init_data

# Пересобрать и перезапустить бота (после изменения кода)
docker-compose up -d --build bot
```

### Очистка

```bash
# Остановить и удалить контейнеры (данные сохранятся)
docker-compose down

# Удалить контейнеры и все данные (PostgreSQL, Redis)
docker-compose down -v

# Удалить неиспользуемые образы
docker image prune -a
```

## 📂 Структура Docker

```
brow_bot/
├── Dockerfile              # Образ для бота
├── docker-compose.yml      # Оркестрация сервисов
├── .dockerignore          # Исключения при сборке
├── .env                   # Переменные окружения (создать!)
├── .env.example           # Пример переменных окружения
└── logs/                  # Логи бота (создается автоматически)
```

## 🔧 Настройка

### Переменные окружения

Все настройки можно изменить в файле `.env`:

```env
# Обязательные параметры
BOT_TOKEN=your_token                    # Токен бота
MASTER_TELEGRAM_ID=your_id              # ID мастера

# Настройки работы
WORK_START_HOUR=9                       # Начало рабочего дня
WORK_END_HOUR=20                        # Конец рабочего дня
APPOINTMENT_DURATION_MINUTES=60         # Длительность сеанса

# Скидки
REFERRAL_DISCOUNT_PERCENT=10            # Скидка за реферала
REVIEW_DISCOUNT_PERCENT=10              # Скидка за отзыв

# Уведомления
NOTIFY_ON_NEW_APPOINTMENT=True
NOTIFY_ON_CANCELLATION=True
NOTIFY_ON_REVIEW=True
```

### Изменение портов

Если порты 5432 (PostgreSQL) или 6379 (Redis) заняты, измените их в `docker-compose.yml`:

```yaml
postgres:
  ports:
    - "15432:5432"  # Внешний порт:Внутренний порт

redis:
  ports:
    - "16379:6379"
```

## 🐛 Решение проблем

### Бот не запускается

```bash
# Проверьте логи
docker-compose logs bot

# Проверьте статус всех сервисов
docker-compose ps

# Убедитесь, что БД и Redis запущены
docker-compose logs postgres
docker-compose logs redis
```

### Ошибки подключения к БД

```bash
# Проверьте, что PostgreSQL готов принимать соединения
docker-compose exec postgres pg_isready -U postgres

# Перезапустите БД
docker-compose restart postgres

# Пересоздайте контейнеры
docker-compose down && docker-compose up -d
```

### Ошибки при инициализации данных

```bash
# Удалите БД и пересоздайте
docker-compose down -v
docker-compose up -d
docker-compose run --rm init_data
```

### Порты уже заняты

```bash
# Найдите процесс, занимающий порт (например, 5432)
# Windows
netstat -ano | findstr :5432

# Linux/Mac
lsof -i :5432

# Остановите процесс или измените порт в docker-compose.yml
```

### Проблемы с разрешениями (Linux)

```bash
# Дайте права на папку с логами
sudo chown -R $USER:$USER logs/

# Или запустите с sudo (не рекомендуется)
sudo docker-compose up -d
```

## 📊 Мониторинг

### Просмотр логов в реальном времени

```bash
# Все логи
docker-compose logs -f

# Только бот
docker-compose logs -f bot

# Последние 100 строк
docker-compose logs --tail=100 bot
```

### Использование ресурсов

```bash
# Статистика контейнеров
docker stats

# Использование дискового пространства
docker system df
```

## 🔐 Безопасность

1. **Никогда не коммитьте `.env` в Git**
2. **Используйте сильные пароли для PostgreSQL в production**
3. **Ограничьте доступ к портам** (закройте 5432 и 6379 для внешнего доступа)
4. **Регулярно обновляйте образы**:

```bash
docker-compose pull
docker-compose up -d --build
```

## 🚀 Production рекомендации

Для production окружения рекомендуется:

1. Использовать внешнюю БД (например, managed PostgreSQL)
2. Настроить backup БД
3. Использовать Docker Secrets для чувствительных данных
4. Настроить мониторинг и алерты
5. Использовать reverse proxy (nginx) перед ботом
6. Настроить логирование в централизованную систему

Пример для production:

```yaml
# docker-compose.prod.yml
services:
  bot:
    environment:
      DATABASE_URL: postgresql+asyncpg://user:pass@external-db:5432/brow_bot
    deploy:
      replicas: 1
      restart_policy:
        condition: on-failure
        max_attempts: 3
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
```

## 📚 Дополнительная информация

- [Документация Docker](https://docs.docker.com/)
- [Документация Docker Compose](https://docs.docker.com/compose/)
- [README проекта](README.md)
- [Быстрый старт](QUICKSTART.md)

## 💬 Поддержка

Если возникли проблемы:
1. Проверьте логи: `docker-compose logs -f bot`
2. Убедитесь, что все переменные окружения настроены
3. Проверьте, что БД и Redis запущены: `docker-compose ps`
4. Попробуйте пересоздать контейнеры: `docker-compose down && docker-compose up -d`

---

**Готово! 🎉** Ваш бот должен работать. Откройте его в Telegram и отправьте `/start`


