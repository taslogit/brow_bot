# ✅ Docker Setup Complete!

## 🎉 Поздравляем!

Ваш проект полностью подготовлен для запуска в Docker!

---

## 📦 Что было создано

### Основные Docker файлы

| Файл | Описание |
|------|----------|
| `Dockerfile` | Образ Docker для бота |
| `docker-compose.yml` | Оркестрация сервисов (PostgreSQL + Redis + Bot) |
| `.dockerignore` | Исключения при сборке образа |
| `.gitignore` | Исключения для Git (включая .env) |
| `env.example` | Шаблон переменных окружения |

### Скрипты для Windows

| Файл | Описание |
|------|----------|
| `docker-start.bat` | Автоматический запуск с проверками |
| `docker-stop.bat` | Остановка всех сервисов |
| `docker-logs.bat` | Просмотр логов в реальном времени |

### Скрипты для Linux/Mac

| Файл | Описание |
|------|----------|
| `docker-start.sh` | Автоматический запуск с проверками |
| `docker-stop.sh` | Остановка всех сервисов |
| `docker-logs.sh` | Просмотр логов в реальном времени |

### Утилиты

| Файл | Описание |
|------|----------|
| `Makefile` | Make команды для удобной работы |

### Документация

| Файл | Описание |
|------|----------|
| `INSTALLATION.md` | 📘 Полная инструкция по установке |
| `DOCKER_README.md` | 📗 Полная документация по Docker |
| `DOCKER_COMMANDS.md` | 📙 Шпаргалка по командам |
| `DOCKER_FILES_OVERVIEW.md` | 📕 Обзор всех Docker файлов |
| `QUICKSTART.md` | ⚡ Обновлен с инструкциями Docker |
| `README.md` | 📖 Обновлен с разделом Docker |

---

## 🚀 Как запустить

### Вариант 1: Автоматические скрипты (Самый простой)

#### Windows:
```bash
# 1. Создайте .env файл из шаблона
copy env.example .env

# 2. Отредактируйте .env и укажите:
#    - BOT_TOKEN (от @BotFather)
#    - MASTER_TELEGRAM_ID (от @userinfobot)

# 3. Запустите
docker-start.bat
```

#### Linux/Mac:
```bash
# 1. Создайте .env файл из шаблона
cp env.example .env

# 2. Отредактируйте .env и укажите:
#    - BOT_TOKEN (от @BotFather)
#    - MASTER_TELEGRAM_ID (от @userinfobot)

# 3. Дайте права на выполнение
chmod +x docker-start.sh docker-stop.sh docker-logs.sh

# 4. Запустите
./docker-start.sh
```

### Вариант 2: Make (если установлен)

```bash
# Первый запуск
make first-run

# Последующие запуски
make up

# Остановка
make down

# Логи
make logs

# Справка
make help
```

### Вариант 3: Docker Compose напрямую

```bash
# 1. Создайте .env
cp env.example .env
# Отредактируйте .env

# 2. Запустите сервисы
docker-compose up -d

# 3. Инициализируйте данные
docker-compose run --rm init_data

# 4. Проверьте логи
docker-compose logs -f bot
```

---

## 📋 Пошаговая инструкция

### Шаг 1: Получите токены Telegram

#### BOT_TOKEN:
1. Откройте [@BotFather](https://t.me/BotFather) в Telegram
2. Отправьте `/newbot`
3. Следуйте инструкциям
4. Скопируйте токен (выглядит как: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)

#### MASTER_TELEGRAM_ID:
1. Откройте [@userinfobot](https://t.me/userinfobot) в Telegram
2. Отправьте `/start`
3. Скопируйте ваш ID (число, например: `123456789`)

### Шаг 2: Настройте .env

```bash
# Создайте .env из шаблона
cp env.example .env   # Linux/Mac
copy env.example .env  # Windows
```

Откройте `.env` и измените:
```env
BOT_TOKEN=ваш_токен_от_BotFather
MASTER_TELEGRAM_ID=ваш_id_от_userinfobot
```

Остальные параметры можно оставить по умолчанию для Docker.

### Шаг 3: Запустите Docker

Выберите один из способов выше (рекомендуем автоматические скрипты).

### Шаг 4: Проверьте работу

```bash
# Проверьте статус
docker-compose ps

# Все три сервиса должны быть "Up (healthy)"

# Проверьте логи
docker-compose logs bot

# Должны увидеть "Bot started successfully"
```

### Шаг 5: Протестируйте бота

1. Откройте вашего бота в Telegram
2. Отправьте `/start`
3. Вы должны увидеть приветственное сообщение
4. Попробуйте создать запись
5. Отправьте `/master` для доступа к панели мастера

---

## 🎯 Полезные команды

```bash
# Запуск
docker-compose up -d

# Остановка
docker-compose down

# Перезапуск бота
docker-compose restart bot

# Логи в реальном времени
docker-compose logs -f bot

# Статус сервисов
docker-compose ps

# Инициализация данных
docker-compose run --rm init_data

# Backup БД
docker-compose exec postgres pg_dump -U postgres brow_bot > backup.sql

# Подключение к БД
docker-compose exec postgres psql -U postgres -d brow_bot
```

---

## 📊 Что включено в Docker Compose

### 3 сервиса:

1. **PostgreSQL** - База данных
   - Порт: 5432
   - База: brow_bot
   - Пользователь: postgres
   - Пароль: postgres

2. **Redis** - Кеш и очереди
   - Порт: 6379

3. **Bot** - Telegram бот
   - Зависит от PostgreSQL и Redis
   - Автоматический перезапуск
   - Логи в папке `logs/`

### Volumes (постоянное хранилище):

- `postgres_data` - Данные PostgreSQL
- `redis_data` - Данные Redis

**Важно:** При `docker-compose down` данные сохраняются!

---

## 📚 Документация

### Для начала работы:
1. **[INSTALLATION.md](INSTALLATION.md)** - Полная инструкция по установке
2. **[QUICKSTART.md](QUICKSTART.md)** - Быстрый старт

### Для работы с Docker:
1. **[DOCKER_README.md](DOCKER_README.md)** - Подробная документация
2. **[DOCKER_COMMANDS.md](DOCKER_COMMANDS.md)** - Шпаргалка по командам
3. **[DOCKER_FILES_OVERVIEW.md](DOCKER_FILES_OVERVIEW.md)** - Обзор файлов

### Общая информация:
1. **[README.md](README.md)** - Основная документация проекта
2. **[PROJECT_SUMMARY.md](PROJECT_SUMMARY.md)** - Описание проекта

---

## 🔧 Настройка

### Все настройки в .env файле:

```env
# Обязательные
BOT_TOKEN=your_token              # От @BotFather
MASTER_TELEGRAM_ID=your_id        # От @userinfobot

# Опциональные (имеют значения по умолчанию)
WORK_START_HOUR=9                 # Начало рабочего дня
WORK_END_HOUR=20                  # Конец рабочего дня
APPOINTMENT_DURATION_MINUTES=60   # Длительность сеанса
REFERRAL_DISCOUNT_PERCENT=10      # Скидка за реферала
REVIEW_DISCOUNT_PERCENT=10        # Скидка за отзыв
```

### Изменение портов (если заняты):

В `docker-compose.yml`:
```yaml
postgres:
  ports:
    - "15432:5432"  # Вместо 5432

redis:
  ports:
    - "16379:6379"  # Вместо 6379
```

---

## 🐛 Решение проблем

### Docker не запускается

**Windows/Mac:**
- Убедитесь, что Docker Desktop запущен
- Проверьте в трее/меню

**Linux:**
```bash
sudo systemctl status docker
sudo systemctl start docker
```

### Порты заняты

Измените порты в `docker-compose.yml` (см. выше)

### Бот не отвечает

```bash
# Проверьте логи
docker-compose logs bot

# Проверьте статус
docker-compose ps

# Перезапустите
docker-compose restart bot
```

### Ошибки БД

```bash
# Проверьте PostgreSQL
docker-compose exec postgres pg_isready -U postgres

# Проверьте логи
docker-compose logs postgres

# Пересоздайте контейнеры
docker-compose down
docker-compose up -d
```

### Полная переустановка

```bash
# Удалить всё (включая данные)
docker-compose down -v

# Пересобрать
docker-compose build --no-cache

# Запустить
docker-compose up -d

# Инициализировать
docker-compose run --rm init_data
```

---

## ✅ Проверка работы

### 1. Проверьте статус сервисов

```bash
docker-compose ps
```

Должны видеть:
```
NAME                 STATUS
brow_bot_postgres    Up (healthy)
brow_bot_redis       Up (healthy)
brow_bot             Up
```

### 2. Проверьте логи бота

```bash
docker-compose logs bot
```

Должны видеть: "Bot started successfully" или аналогичное

### 3. Проверьте PostgreSQL

```bash
docker-compose exec postgres pg_isready -U postgres
```

Должно вернуть: `accepting connections`

### 4. Проверьте Redis

```bash
docker-compose exec redis redis-cli ping
```

Должно вернуть: `PONG`

### 5. Протестируйте в Telegram

1. Откройте бота
2. Отправьте `/start`
3. Создайте тестовую запись
4. Отправьте `/master` (должны увидеть панель мастера)
5. Проверьте уведомления мастера

---

## 🎉 Всё готово!

Ваш Telegram бот успешно настроен и готов к работе!

### Следующие шаги:

1. ✅ **Настройте услуги** - `/master` → "💅 Услуги"
2. ✅ **Протестируйте функции** - записи, отзывы, рефералы
3. ✅ **Поделитесь ботом** с клиентами
4. ✅ **Начните принимать записи!**

### Полезные ссылки:

- **Проблемы?** → [DOCKER_README.md](DOCKER_README.md)
- **Команды?** → [DOCKER_COMMANDS.md](DOCKER_COMMANDS.md)
- **Установка?** → [INSTALLATION.md](INSTALLATION.md)

---

## 🌟 Возможности бота

### Для клиентов:
- 📅 Онлайн запись 24/7
- ⏰ Автоматические напоминания
- 💅 Каталог услуг с ценами
- ⭐ Система отзывов (скидка за отзыв)
- 🎁 Реферальная программа (приведи друга - получи скидку)
- 👤 Личный профиль со статистикой

### Для мастера:
- 🔔 Уведомления о записях/отменах/отзывах
- 📅 Просмотр всех записей
- ✅ Управление записями
- 📝 Заметки о клиентах
- 📊 Статистика и аналитика
- 💡 Умные подсказки
- 💅 Управление услугами

---

## 💬 Поддержка

Если возникли проблемы:

1. Проверьте логи: `docker-compose logs -f bot`
2. Прочитайте [DOCKER_README.md](DOCKER_README.md)
3. Проверьте [DOCKER_COMMANDS.md](DOCKER_COMMANDS.md)
4. Убедитесь, что `.env` настроен правильно

---

**Удачи с вашим ботом! 🚀**

*Создано с помощью Docker для максимального удобства развертывания*


