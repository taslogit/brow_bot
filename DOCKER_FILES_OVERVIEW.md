# 📦 Обзор Docker файлов

Этот документ описывает все файлы, связанные с Docker в проекте.

## 📁 Структура Docker файлов

```
brow_bot/
├── Dockerfile                  # Образ Docker для бота
├── docker-compose.yml          # Оркестрация сервисов
├── .dockerignore              # Исключения при сборке образа
├── .gitignore                 # Исключения для Git
│
├── docker-start.bat           # Скрипт запуска (Windows)
├── docker-stop.bat            # Скрипт остановки (Windows)
├── docker-logs.bat            # Просмотр логов (Windows)
│
├── docker-start.sh            # Скрипт запуска (Linux/Mac)
├── docker-stop.sh             # Скрипт остановки (Linux/Mac)
├── docker-logs.sh             # Просмотр логов (Linux/Mac)
│
├── Makefile                   # Команды make для упрощения работы
│
├── DOCKER_README.md           # Полная документация по Docker
├── DOCKER_COMMANDS.md         # Шпаргалка по командам
└── DOCKER_FILES_OVERVIEW.md   # Этот файл
```

## 📄 Описание файлов

### Основные файлы

#### `Dockerfile`
Описание Docker образа для бота. Содержит:
- Базовый образ Python 3.11
- Установку системных зависимостей
- Установку Python пакетов
- Настройку безопасности (непривилегированный пользователь)

#### `docker-compose.yml`
Оркестрация трех сервисов:
- **postgres** - База данных PostgreSQL
- **redis** - Кеш и очереди Redis
- **bot** - Telegram бот

Включает:
- Настройку сетей
- Volumes для данных
- Health checks
- Зависимости между сервисами
- Переменные окружения

#### `.dockerignore`
Файлы, которые не копируются в Docker образ:
- Git файлы
- Python кеш
- Виртуальные окружения
- IDE настройки
- Логи
- Документация (кроме README)

### Скрипты запуска

#### Windows скрипты (.bat)

**`docker-start.bat`**
- Проверяет наличие Docker
- Создает .env если отсутствует
- Проверяет настройки
- Запускает сервисы
- Инициализирует данные
- Выводит полезные команды

**`docker-stop.bat`**
- Останавливает все сервисы
- Сохраняет данные в volumes

**`docker-logs.bat`**
- Показывает логи бота в реальном времени

#### Linux/Mac скрипты (.sh)

Аналогичные функции, что и Windows скрипты, но для Unix систем.

**Использование:**
```bash
chmod +x docker-start.sh docker-stop.sh docker-logs.sh
./docker-start.sh
```

### Утилиты

#### `Makefile`
Удобные команды для работы с Docker:

```bash
make help      # Справка
make build     # Сборка образов
make up        # Запуск сервисов
make down      # Остановка
make restart   # Перезапуск бота
make logs      # Просмотр логов
make init      # Инициализация данных
make clean     # Полная очистка
make backup    # Backup БД
make restore   # Восстановление БД
make ps        # Статус сервисов
```

### Документация

#### `DOCKER_README.md`
Полная документация включает:
- Предварительные требования
- Быстрый старт
- Все команды
- Решение проблем
- Production рекомендации
- Безопасность

#### `DOCKER_COMMANDS.md`
Шпаргалка по командам Docker:
- Основные команды
- Работа с БД
- Диагностика
- Отладка
- Логи и мониторинг
- Очистка

#### `DOCKER_FILES_OVERVIEW.md`
Текущий файл - обзор всех Docker файлов.

## 🚀 Быстрый старт

### 1. Windows

```bash
# Запуск
docker-start.bat

# Остановка
docker-stop.bat

# Логи
docker-logs.bat
```

### 2. Linux/Mac

```bash
# Запуск
chmod +x docker-start.sh
./docker-start.sh

# Остановка
./docker-stop.sh

# Логи
./docker-logs.sh
```

### 3. Make (Linux/Mac/Windows с Make)

```bash
# Первый запуск
make first-run

# Последующие запуски
make up

# Остановка
make down

# Логи
make logs
```

### 4. Docker Compose напрямую

```bash
# Запуск
docker-compose up -d

# Инициализация
docker-compose run --rm init_data

# Остановка
docker-compose down

# Логи
docker-compose logs -f bot
```

## 🔧 Настройка

### Переменные окружения (.env)

Создайте файл `.env` в корне проекта:

```env
# Обязательные
BOT_TOKEN=your_bot_token_here
MASTER_TELEGRAM_ID=your_telegram_id_here

# Опциональные (имеют значения по умолчанию)
WORK_START_HOUR=9
WORK_END_HOUR=20
APPOINTMENT_DURATION_MINUTES=60
REFERRAL_DISCOUNT_PERCENT=10
REVIEW_DISCOUNT_PERCENT=10
```

### Получение токенов

**BOT_TOKEN:**
1. Найдите [@BotFather](https://t.me/BotFather)
2. Отправьте `/newbot`
3. Следуйте инструкциям
4. Скопируйте токен

**MASTER_TELEGRAM_ID:**
1. Найдите [@userinfobot](https://t.me/userinfobot)
2. Отправьте `/start`
3. Скопируйте ID

## 📊 Сервисы

### PostgreSQL
- **Порт:** 5432
- **База:** brow_bot
- **Пользователь:** postgres
- **Пароль:** postgres
- **Volume:** postgres_data

### Redis
- **Порт:** 6379
- **Volume:** redis_data

### Bot
- Зависит от postgres и redis
- Автоматический перезапуск
- Логи в папке logs/

## 🗄️ Volumes

Данные хранятся в Docker volumes:
- `postgres_data` - данные PostgreSQL
- `redis_data` - данные Redis

**Важно:** При выполнении `docker-compose down` volumes сохраняются. Для полного удаления используйте `docker-compose down -v`.

## 🐛 Решение проблем

### Порты заняты

Измените порты в `docker-compose.yml`:

```yaml
postgres:
  ports:
    - "15432:5432"  # Вместо 5432

redis:
  ports:
    - "16379:6379"  # Вместо 6379
```

### Docker не запускается

- **Windows/Mac:** Убедитесь, что Docker Desktop запущен
- **Linux:** Проверьте службу: `sudo systemctl status docker`

### Ошибки при сборке

```bash
# Очистите кеш и пересоберите
docker-compose build --no-cache
docker-compose up -d
```

### Логи для диагностики

```bash
# Все сервисы
docker-compose logs

# Конкретный сервис
docker-compose logs bot
docker-compose logs postgres
docker-compose logs redis

# В реальном времени
docker-compose logs -f bot
```

## 📚 Дополнительная информация

- **Основная документация:** [README.md](README.md)
- **Docker подробно:** [DOCKER_README.md](DOCKER_README.md)
- **Команды Docker:** [DOCKER_COMMANDS.md](DOCKER_COMMANDS.md)
- **Быстрый старт:** [QUICKSTART.md](QUICKSTART.md)

## 🎯 Рекомендации

### Для разработки
1. Используйте скрипты `docker-start.*` для быстрого запуска
2. Держите `.env` локальным (не коммитьте в Git)
3. Используйте `docker-compose logs -f bot` для отладки
4. Делайте backup БД перед экспериментами

### Для production
1. Используйте внешнюю БД (managed PostgreSQL)
2. Настройте сильные пароли
3. Ограничьте доступ к портам
4. Настройте мониторинг и алерты
5. Регулярно делайте backup
6. Обновляйте образы для безопасности

## ✅ Проверка работоспособности

```bash
# 1. Проверьте статус
docker-compose ps

# Все три сервиса должны быть Up (healthy)

# 2. Проверьте логи бота
docker-compose logs bot

# Должно быть "Bot started successfully" или аналогичное

# 3. Проверьте БД
docker-compose exec postgres pg_isready -U postgres

# Должно вернуть: accepting connections

# 4. Проверьте Redis
docker-compose exec redis redis-cli ping

# Должно вернуть: PONG

# 5. Откройте бота в Telegram и отправьте /start
```

## 🎉 Готово!

Теперь у вас есть полностью настроенная Docker среда для Telegram бота!

Для запуска просто выполните:
- **Windows:** `docker-start.bat`
- **Linux/Mac:** `./docker-start.sh`
- **Make:** `make first-run`

**Нужна помощь?** Смотрите [DOCKER_README.md](DOCKER_README.md) или [DOCKER_COMMANDS.md](DOCKER_COMMANDS.md)


