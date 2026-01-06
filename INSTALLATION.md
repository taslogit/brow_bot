# 🚀 Полная инструкция по установке

Это пошаговое руководство поможет вам установить и запустить Telegram бота для бровиста.

## 📋 Содержание

1. [Предварительные требования](#предварительные-требования)
2. [Получение токенов Telegram](#получение-токенов-telegram)
3. [Установка с Docker (Рекомендуется)](#установка-с-docker)
4. [Установка без Docker](#установка-без-docker)
5. [Проверка работы](#проверка-работы)
6. [Первые шаги](#первые-шаги)

---

## 📦 Предварительные требования

### Вариант 1: С Docker (Рекомендуется)

Вам нужно только:
- ✅ [Docker Desktop](https://www.docker.com/products/docker-desktop) (Windows/Mac)
- ✅ Или Docker + Docker Compose (Linux)

### Вариант 2: Без Docker

Вам нужно:
- ✅ Python 3.10 или выше
- ✅ PostgreSQL 12 или выше
- ✅ Redis (опционально)
- ✅ Git (для клонирования репозитория)

---

## 🔑 Получение токенов Telegram

### 1. Получение BOT_TOKEN

1. Откройте Telegram
2. Найдите бота [@BotFather](https://t.me/BotFather)
3. Отправьте команду `/newbot`
4. Придумайте имя для бота (например: "Мой Салон Бровей")
5. Придумайте username для бота (должен заканчиваться на "bot", например: "my_brow_salon_bot")
6. BotFather пришлет вам токен в формате: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`
7. **СОХРАНИТЕ этот токен** - он понадобится для настройки

### 2. Получение MASTER_TELEGRAM_ID

1. Найдите бота [@userinfobot](https://t.me/userinfobot)
2. Отправьте команду `/start`
3. Бот пришлет вам информацию, включая ваш ID
4. **СОХРАНИТЕ ваш ID** (это числовой идентификатор, например: 123456789)

---

## 🐳 Установка с Docker

### Шаг 1: Установка Docker

#### Windows:
1. Скачайте [Docker Desktop для Windows](https://www.docker.com/products/docker-desktop)
2. Запустите установщик
3. Следуйте инструкциям
4. После установки запустите Docker Desktop

#### Mac:
1. Скачайте [Docker Desktop для Mac](https://www.docker.com/products/docker-desktop)
2. Перетащите Docker в папку Applications
3. Запустите Docker из Applications
4. Следуйте инструкциям начальной настройки

#### Linux (Ubuntu/Debian):
```bash
# Обновите пакеты
sudo apt update

# Установите Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Добавьте пользователя в группу docker
sudo usermod -aG docker $USER

# Установите Docker Compose
sudo apt install docker-compose-plugin

# Перезайдите в систему или выполните
newgrp docker
```

### Шаг 2: Клонирование проекта

```bash
# Клонируйте репозиторий
git clone <your-repo-url>
cd brow_bot
```

Или скачайте ZIP архив и распакуйте.

### Шаг 3: Настройка переменных окружения

1. Скопируйте файл примера:

**Windows:**
```bash
copy env.example .env
```

**Linux/Mac:**
```bash
cp env.example .env
```

2. Откройте файл `.env` в текстовом редакторе (Notepad++, VSCode, nano, vim и т.д.)

3. Замените значения:
```env
BOT_TOKEN=ваш_токен_от_BotFather
MASTER_TELEGRAM_ID=ваш_telegram_id
```

4. Сохраните файл

### Шаг 4: Запуск

#### Windows:
```bash
docker-start.bat
```

#### Linux/Mac:
```bash
chmod +x docker-start.sh
./docker-start.sh
```

#### Или используйте Docker Compose напрямую:
```bash
docker-compose up -d
docker-compose run --rm init_data
```

### Шаг 5: Проверка

```bash
# Проверьте статус
docker-compose ps

# Посмотрите логи
docker-compose logs -f bot
```

Вы должны увидеть сообщение типа "Bot started successfully" в логах.

---

## 📦 Установка без Docker

### Шаг 1: Установка Python

#### Windows:
1. Скачайте Python с [python.org](https://www.python.org/downloads/)
2. Запустите установщик
3. ✅ **ВАЖНО:** Поставьте галочку "Add Python to PATH"
4. Выберите "Install Now"

#### Linux (Ubuntu/Debian):
```bash
sudo apt update
sudo apt install python3.10 python3.10-venv python3-pip
```

#### Mac:
```bash
# С помощью Homebrew
brew install python@3.10
```

### Шаг 2: Установка PostgreSQL

#### Windows:
1. Скачайте PostgreSQL с [postgresql.org](https://www.postgresql.org/download/windows/)
2. Запустите установщик
3. Запомните пароль для пользователя postgres
4. Используйте порт 5432 (по умолчанию)

#### Linux (Ubuntu/Debian):
```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

#### Mac:
```bash
brew install postgresql
brew services start postgresql
```

### Шаг 3: Установка Redis (опционально)

#### Windows:
1. Скачайте Redis для Windows с [GitHub](https://github.com/microsoftarchive/redis/releases)
2. Распакуйте и запустите `redis-server.exe`

#### Linux:
```bash
sudo apt install redis-server
sudo systemctl start redis
sudo systemctl enable redis
```

#### Mac:
```bash
brew install redis
brew services start redis
```

### Шаг 4: Клонирование проекта

```bash
git clone <your-repo-url>
cd brow_bot
```

### Шаг 5: Создание виртуального окружения

```bash
# Создать виртуальное окружение
python -m venv venv

# Активировать

# Windows:
venv\Scripts\activate

# Linux/Mac:
source venv/bin/activate
```

### Шаг 6: Установка зависимостей

```bash
pip install -r requirements.txt
```

### Шаг 7: Создание базы данных

```bash
# Подключитесь к PostgreSQL

# Windows (PowerShell):
& 'C:\Program Files\PostgreSQL\15\bin\psql.exe' -U postgres

# Linux/Mac:
sudo -u postgres psql

# Создайте базу данных:
CREATE DATABASE brow_bot;
\q
```

### Шаг 8: Настройка .env

1. Скопируйте файл примера:

**Windows:**
```bash
copy env.example .env
```

**Linux/Mac:**
```bash
cp env.example .env
```

2. Откройте `.env` и настройте:

```env
BOT_TOKEN=ваш_токен_от_BotFather
MASTER_TELEGRAM_ID=ваш_telegram_id
DATABASE_URL=postgresql+asyncpg://postgres:ваш_пароль@localhost:5432/brow_bot
REDIS_URL=redis://localhost:6379/0
```

### Шаг 9: Инициализация данных

```bash
python init_data.py
```

### Шаг 10: Запуск бота

```bash
python run.py
```

---

## ✅ Проверка работы

### 1. Проверка запуска

Если вы видите в консоли/логах:
```
INFO: Bot started successfully
```
или аналогичное сообщение - всё работает!

### 2. Тест в Telegram

1. Откройте Telegram
2. Найдите вашего бота по username (который вы создали в BotFather)
3. Отправьте `/start`
4. Вы должны увидеть приветственное сообщение с меню

### 3. Проверка панели мастера

1. В том же боте отправьте `/master`
2. Вы должны увидеть панель мастера с кнопками управления

### 4. Проверка записи

1. Нажмите "📅 Записаться"
2. Выберите услугу
3. Выберите дату и время
4. Подтвердите запись
5. Вы должны получить подтверждение
6. Мастер должен получить уведомление

---

## 🎯 Первые шаги

### Для мастера:

1. **Настройте услуги:**
   - Откройте `/master`
   - Выберите "💅 Услуги"
   - Добавьте/измените услуги и цены

2. **Проверьте рабочие часы:**
   - По умолчанию: 9:00 - 20:00
   - Можно изменить в файле `.env`

3. **Протестируйте запись:**
   - Создайте тестовую запись от лица клиента
   - Проверьте панель мастера
   - Попробуйте подтвердить/завершить запись

4. **Настройте уведомления:**
   - Убедитесь, что уведомления приходят
   - При необходимости настройте в `.env`

### Для клиентов:

1. **Поделитесь ботом:**
   - Получите ссылку на бота: `https://t.me/your_bot_username`
   - Разместите в соцсетях, визитках, QR-кодах

2. **Расскажите о функциях:**
   - Онлайн запись 24/7
   - Автоматические напоминания
   - Реферальная программа (скидки за друзей)
   - Скидки за отзывы

---

## 🐛 Решение проблем

### Бот не отвечает

**Проверьте:**
1. Правильность `BOT_TOKEN` в `.env`
2. Что бот запущен (проверьте логи/консоль)
3. Что нет ошибок в логах

**Решение:**
```bash
# Docker
docker-compose logs bot

# Без Docker
# Проверьте консоль, где запущен python run.py
```

### Ошибки базы данных

**Проверьте:**
1. PostgreSQL запущен
2. База данных создана
3. Правильность `DATABASE_URL` в `.env`

**Решение:**
```bash
# Docker
docker-compose exec postgres pg_isready -U postgres

# Без Docker
# Windows:
& 'C:\Program Files\PostgreSQL\15\bin\pg_isready.exe'

# Linux/Mac:
pg_isready
```

### Уведомления не приходят мастеру

**Проверьте:**
1. Правильность `MASTER_TELEGRAM_ID` в `.env`
2. Что мастер начал диалог с ботом (`/start`)

**Решение:**
- Убедитесь, что ID указан правильно
- Перезапустите бота после изменения `.env`

### Порты заняты (Docker)

**Ошибка:** `port is already allocated`

**Решение:**
Измените порты в `docker-compose.yml`:
```yaml
postgres:
  ports:
    - "15432:5432"  # Вместо 5432
```

---

## 📚 Дополнительные ресурсы

- **Полная документация:** [README.md](README.md)
- **Быстрый старт:** [QUICKSTART.md](QUICKSTART.md)
- **Docker инструкции:** [DOCKER_README.md](DOCKER_README.md)
- **Docker команды:** [DOCKER_COMMANDS.md](DOCKER_COMMANDS.md)
- **Обзор файлов:** [DOCKER_FILES_OVERVIEW.md](DOCKER_FILES_OVERVIEW.md)

---

## 🎉 Готово!

Поздравляем! Ваш Telegram бот для бровиста установлен и готов к работе!

### Что дальше?

1. ✅ Настройте услуги и цены
2. ✅ Протестируйте все функции
3. ✅ Поделитесь ботом с клиентами
4. ✅ Начните принимать записи!

### Нужна помощь?

- Проверьте [README.md](README.md) для общей информации
- Смотрите [DOCKER_README.md](DOCKER_README.md) для Docker
- Изучите [DOCKER_COMMANDS.md](DOCKER_COMMANDS.md) для команд

**Удачи! 🚀**


