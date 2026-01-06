# Быстрый старт

## 🐳 Вариант 1: Docker (Рекомендуется)

### Требования:
- Docker Desktop (Windows/Mac) или Docker + Docker Compose (Linux)

### Шаги:

**1. Создайте файл `.env`:**

```env
BOT_TOKEN=ваш_токен_бота
MASTER_TELEGRAM_ID=ваш_telegram_id
```

**2. Запустите:**

Windows:
```bash
docker-start.bat
```

Linux/Mac:
```bash
chmod +x docker-start.sh
./docker-start.sh
```

**3. Готово!** Бот запущен и готов к работе 🎉

📖 Подробная инструкция: [DOCKER_README.md](DOCKER_README.md)

---

## 📦 Вариант 2: Без Docker

### 1. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 2. Настройка окружения

Создайте файл `.env`:

```env
BOT_TOKEN=ваш_токен_бота
MASTER_TELEGRAM_ID=ваш_telegram_id
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/brow_bot
```

### Как получить BOT_TOKEN:
1. Откройте [@BotFather](https://t.me/BotFather) в Telegram
2. Отправьте `/newbot`
3. Следуйте инструкциям
4. Скопируйте токен в `.env`

### Как получить MASTER_TELEGRAM_ID:
1. Откройте [@userinfobot](https://t.me/userinfobot) в Telegram
2. Отправьте `/start`
3. Скопируйте ваш ID в `.env`

### 3. Создание базы данных

```bash
# Подключитесь к PostgreSQL
psql -U postgres

# Создайте базу данных
CREATE DATABASE brow_bot;
\q
```

### 4. Инициализация данных

```bash
python init_data.py
```

Это создаст:
- Услуги по умолчанию
- Рабочие часы
- Подсказки для мастера

### 5. Запуск бота

```bash
python run.py
```

или

```bash
python bot.py
```

---

## 🎯 Первое использование (для обоих вариантов)

### Для клиента:
1. Откройте бота в Telegram
2. Отправьте `/start`
3. Используйте меню для записи

### Для мастера:
1. Откройте бота в Telegram
2. Отправьте `/master`
3. Используйте панель мастера

## 🔧 Решение проблем

### Бот не отвечает
- Проверьте правильность `BOT_TOKEN`
- Убедитесь, что бот запущен

### Ошибки БД
- Проверьте подключение к PostgreSQL
- Убедитесь, что база данных создана
- Проверьте правильность `DATABASE_URL`

### Уведомления не приходят
- Проверьте `MASTER_TELEGRAM_ID`
- Убедитесь, что мастер отправил `/start` боту

## 📝 Следующие шаги

1. Настройте услуги под ваши нужды (через `init_data.py` или админ-панель)
2. Настройте рабочие часы
3. Протестируйте все функции
4. Поделитесь ботом с клиентами!



