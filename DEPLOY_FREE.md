# 🆓 Бесплатный деплой на Railway.app

## Быстрый старт (5 минут)

### Шаг 1: Регистрация на Railway

1. Перейдите на [railway.app](https://railway.app)
2. Нажмите "Start a New Project"
3. Войдите через GitHub (рекомендуется)

### Шаг 2: Создание проекта

1. Нажмите "New Project"
2. Выберите "Deploy from GitHub repo"
3. Выберите ваш репозиторий с ботом
4. Railway автоматически определит проект

### Шаг 3: Добавление сервисов

Railway автоматически создаст Web Service. Теперь нужно добавить базу данных:

1. В проекте нажмите "+ New"
2. Выберите "Database" → "Add PostgreSQL"
3. Railway создаст PostgreSQL базу данных

4. Снова нажмите "+ New"
5. Выберите "Database" → "Add Redis"
6. Railway создаст Redis

### Шаг 4: Настройка переменных окружения

1. Выберите ваш Web Service
2. Перейдите в "Variables"
3. Добавьте следующие переменные:

```env
BOT_TOKEN=ваш_токен_бота
MASTER_TELEGRAM_ID=ваш_telegram_id
WEBAPP_URL=${{RAILWAY_PUBLIC_DOMAIN}}
DATABASE_URL=${{Postgres.DATABASE_URL}}
REDIS_URL=${{Redis.REDIS_URL}}
WORK_START_HOUR=9
WORK_END_HOUR=20
APPOINTMENT_DURATION_MINUTES=60
REFERRAL_DISCOUNT_PERCENT=10
REVIEW_DISCOUNT_PERCENT=10
NOTIFY_ON_NEW_APPOINTMENT=True
NOTIFY_ON_CANCELLATION=True
NOTIFY_ON_REVIEW=True
```

**Важно:**
- `${{RAILWAY_PUBLIC_DOMAIN}}` - автоматически заменится на ваш домен Railway
- `${{Postgres.DATABASE_URL}}` - автоматически подключится к вашей PostgreSQL
- `${{Redis.REDIS_URL}}` - автоматически подключится к вашему Redis

### Шаг 5: Настройка деплоя

1. В Web Service перейдите в "Settings"
2. Убедитесь, что:
   - **Root Directory**: `/` (корень проекта)
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn webapp:app --host 0.0.0.0 --port $PORT`

### Шаг 6: Публичный домен

1. В Web Service перейдите в "Settings"
2. Найдите раздел "Networking"
3. Нажмите "Generate Domain"
4. Railway создаст домен вида: `your-app.up.railway.app`
5. Скопируйте этот URL

### Шаг 7: Обновление переменной WEBAPP_URL

1. Вернитесь в "Variables"
2. Обновите `WEBAPP_URL` на ваш Railway домен:
   ```env
   WEBAPP_URL=https://your-app.up.railway.app
   ```

### Шаг 8: Деплой

1. Railway автоматически начнет деплой при пуше в GitHub
2. Или нажмите "Deploy" вручную
3. Дождитесь завершения деплоя (2-5 минут)

### Шаг 9: Инициализация базы данных

После первого деплоя нужно инициализировать БД:

1. В Web Service откройте "Deployments"
2. Найдите последний деплой
3. Нажмите на него и откройте "View Logs"
4. Или используйте Railway CLI:

```bash
# Установите Railway CLI
npm i -g @railway/cli

# Логин
railway login

# Подключитесь к проекту
railway link

# Запустите инициализацию
railway run python init_data.py
```

### Шаг 10: Настройка в BotFather

1. Откройте [@BotFather](https://t.me/BotFather)
2. Отправьте `/mybots`
3. Выберите вашего бота
4. Выберите "Bot Settings" → "Menu Button"
5. Выберите "Configure Menu Button"
6. Введите URL: `https://your-app.up.railway.app`
7. Сохраните

### Шаг 11: Проверка работы

1. Откройте бота в Telegram
2. Нажмите кнопку "🌐 Открыть приложение"
3. Mini App должен открыться!

---

## 🎯 Альтернатива: Render.com (тоже бесплатно)

Если Railway не подходит, используйте Render:

### Шаг 1: Регистрация

1. Перейдите на [render.com](https://render.com)
2. Войдите через GitHub

### Шаг 2: Создание сервисов

1. **PostgreSQL Database:**
   - New → PostgreSQL
   - Name: `brow-bot-db`
   - Plan: Free
   - Создайте

2. **Redis Instance:**
   - New → Redis
   - Name: `brow-bot-redis`
   - Plan: Free
   - Создайте

3. **Web Service:**
   - New → Web Service
   - Connect ваш GitHub репозиторий
   - Name: `brow-bot-web`
   - Environment: Python 3
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn webapp:app --host 0.0.0.0 --port $PORT`
   - Plan: Free

### Шаг 3: Переменные окружения

В Web Service добавьте:

```env
BOT_TOKEN=ваш_токен
MASTER_TELEGRAM_ID=ваш_id
WEBAPP_URL=https://brow-bot-web.onrender.com
DATABASE_URL=<скопируйте из PostgreSQL сервиса>
REDIS_URL=<скопируйте из Redis сервиса>
WORK_START_HOUR=9
WORK_END_HOUR=20
APPOINTMENT_DURATION_MINUTES=60
REFERRAL_DISCOUNT_PERCENT=10
REVIEW_DISCOUNT_PERCENT=10
NOTIFY_ON_NEW_APPOINTMENT=True
NOTIFY_ON_CANCELLATION=True
NOTIFY_ON_REVIEW=True
```

### Шаг 4: Деплой

Render автоматически задеплоит при пуше в GitHub.

---

## 🔧 Полезные команды Railway CLI

```bash
# Установка CLI
npm i -g @railway/cli

# Логин
railway login

# Подключение к проекту
railway link

# Просмотр логов
railway logs

# Запуск команды в контейнере
railway run python init_data.py

# Просмотр переменных
railway variables
```

---

## ⚠️ Важные моменты

1. **Бесплатный тариф Railway:**
   - 500 часов в месяц
   - 5$ кредитов
   - Достаточно для небольшого бота

2. **Бесплатный тариф Render:**
   - Сервис "засыпает" после 15 минут бездействия
   - Первый запрос может быть медленным (пробуждение)
   - Для бота это нормально

3. **Домен:**
   - Railway: `your-app.up.railway.app`
   - Render: `your-app.onrender.com`
   - Оба поддерживают HTTPS автоматически

4. **База данных:**
   - На бесплатном тарифе данные хранятся 90 дней
   - Для продакшена лучше использовать платный тариф

---

## 🐛 Решение проблем

### Деплой не запускается

1. Проверьте логи в Railway/Render
2. Убедитесь, что все переменные окружения установлены
3. Проверьте, что `requirements.txt` корректен

### База данных не подключается

1. Проверьте `DATABASE_URL` в переменных
2. Убедитесь, что PostgreSQL сервис запущен
3. Проверьте логи подключения

### Mini App не открывается

1. Проверьте, что `WEBAPP_URL` правильный
2. Убедитесь, что URL настроен в BotFather
3. Проверьте логи веб-сервиса

---

## 📊 Мониторинг

### Railway

1. В проекте вы увидите метрики использования
2. Логи доступны в реальном времени
3. Можно настроить алерты

### Render

1. В Dashboard видны метрики
2. Логи доступны в разделе Logs
3. Можно настроить уведомления

---

## 💰 Стоимость

**Railway:**
- Бесплатно: 500 часов/месяц
- Платно: от $5/месяц

**Render:**
- Бесплатно: с ограничениями
- Платно: от $7/месяц

Для начала бесплатного тарифа достаточно!

---

Удачи с деплоем! 🚀

