# Настройка Telegram Mini App

## Что было создано

1. **FastAPI веб-приложение** (`webapp.py`) - сервер для Mini App
2. **HTML/CSS/JS интерфейс** - красивый современный дизайн
3. **API endpoints** - для работы с услугами, записями, отзывами
4. **WebApp кнопка** - в главном меню бота

## 🚀 Деплой в продакшен

**Для деплоя Mini App в продакшен смотрите подробную инструкцию: [DEPLOYMENT.md](DEPLOYMENT.md)**

Там описаны варианты деплоя:
- VPS (DigitalOcean, Hetzner, AWS EC2) - рекомендуется
- Railway.app
- Render.com
- Heroku

## Локальный запуск

### 1. Обновите .env файл

Добавьте URL для Mini App:

```env
WEBAPP_URL=http://localhost:8000
```

**Для продакшена** укажите ваш публичный домен:
```env
WEBAPP_URL=https://yourdomain.com
```

### 2. Запустите Docker Compose

```bash
docker-compose up -d
```

Это запустит:
- PostgreSQL
- Redis
- Telegram бот
- **Web App (Mini App)** на порту 8000

### 3. Настройте WebApp URL в BotFather

1. Откройте [@BotFather](https://t.me/BotFather)
2. Отправьте `/mybots`
3. Выберите вашего бота
4. Выберите "Bot Settings" → "Menu Button"
5. Укажите URL вашего Mini App (например: `https://yourdomain.com`)

## Локальная разработка

Для локальной разработки с ngrok:

```bash
# Установите ngrok
ngrok http 8000

# Используйте полученный URL в .env
WEBAPP_URL=https://your-ngrok-url.ngrok.io
```

## Функции Mini App

- 📅 **Просмотр услуг** - список всех доступных услуг
- 📋 **Мои записи** - история записей пользователя
- ⭐ **Отзывы** - просмотр отзывов других клиентов
- 👤 **Профиль** - информация о пользователе и реферальный код
- ✅ **Запись на прием** - выбор услуги, даты и времени

## Дизайн

Mini App имеет современный дизайн с:
- Градиентными цветами (розовая тема)
- Плавными анимациями
- Адаптивной версткой
- Удобной навигацией по вкладкам
- Модальными окнами для записи

## API Endpoints

- `GET /` - главная страница Mini App
- `GET /api/user?telegram_id={id}` - информация о пользователе
- `GET /api/services` - список услуг
- `GET /api/appointments?telegram_id={id}` - записи пользователя
- `GET /api/available-dates?service_id={id}` - доступные даты и время
- `POST /api/appointments` - создание записи
- `GET /api/reviews` - список отзывов

## Проверка работы

1. Откройте бота в Telegram
2. Нажмите кнопку "🌐 Открыть приложение"
3. Mini App должен открыться с красивым интерфейсом

## Решение проблем

### Mini App не открывается

1. Проверьте, что веб-сервер запущен: `docker-compose ps`
2. Проверьте логи: `docker-compose logs webapp`
3. Убедитесь, что URL в BotFather правильный и доступен из интернета

### Ошибки API

1. Проверьте подключение к БД: `docker-compose logs postgres`
2. Проверьте логи веб-приложения: `docker-compose logs webapp`

### Проблемы с дизайном

1. Очистите кеш браузера в Telegram
2. Проверьте консоль браузера (F12 в десктопной версии Telegram)

