# 🚀 Инструкция по деплою Telegram Mini App

## Варианты деплоя

### Вариант 1: VPS (DigitalOcean, Hetzner, AWS EC2) - Рекомендуется

#### Требования
- VPS с Ubuntu 20.04+ (минимум 2GB RAM, 1 CPU)
- Доменное имя (можно получить бесплатно на Freenom или купить)
- SSH доступ к серверу

#### Шаг 1: Подготовка сервера

```bash
# Подключитесь к серверу по SSH
ssh root@your-server-ip

# Обновите систему
apt update && apt upgrade -y

# Установите Docker и Docker Compose
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# Установите Docker Compose
apt install docker-compose-plugin -y

# Установите Nginx (для reverse proxy и SSL)
apt install nginx certbot python3-certbot-nginx -y
```

#### Шаг 2: Настройка домена

1. Настройте DNS записи для вашего домена:
   - A запись: `@` → IP вашего сервера
   - A запись: `www` → IP вашего сервера (опционально)

2. Подождите 5-10 минут для распространения DNS

#### Шаг 3: Клонирование проекта

```bash
# Создайте директорию для проекта
mkdir -p /opt/brow_bot
cd /opt/brow_bot

# Клонируйте репозиторий (или загрузите файлы через SCP)
# Если используете Git:
git clone <your-repo-url> .

# Или загрузите файлы через SCP с вашего компьютера:
# scp -r . root@your-server-ip:/opt/brow_bot/
```

#### Шаг 4: Настройка .env файла

```bash
cd /opt/brow_bot
cp env.example .env
nano .env
```

Обновите следующие параметры:

```env
BOT_TOKEN=your_bot_token
MASTER_TELEGRAM_ID=your_telegram_id

# Используйте доменное имя вместо localhost
WEBAPP_URL=https://yourdomain.com

# Остальные настройки оставьте как есть
DATABASE_URL=postgresql+asyncpg://postgres:postgres@postgres:5432/brow_bot
REDIS_URL=redis://redis:6379/0
```

#### Шаг 5: Настройка Nginx

Создайте конфигурацию Nginx:

```bash
nano /etc/nginx/sites-available/brow_bot
```

Вставьте следующую конфигурацию:

```nginx
server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;

    # Логи
    access_log /var/log/nginx/brow_bot_access.log;
    error_log /var/log/nginx/brow_bot_error.log;

    # Проксирование на Docker контейнер
    location / {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
        
        # Таймауты для WebSocket (если нужно)
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    # Статические файлы (опционально, можно отдавать через Nginx)
    location /static/ {
        proxy_pass http://localhost:8000;
        proxy_cache_valid 200 1h;
        add_header Cache-Control "public, immutable";
    }
}
```

Активируйте конфигурацию:

```bash
ln -s /etc/nginx/sites-available/brow_bot /etc/nginx/sites-enabled/
nginx -t  # Проверка конфигурации
systemctl reload nginx
```

#### Шаг 6: Установка SSL сертификата

```bash
# Получите SSL сертификат от Let's Encrypt
certbot --nginx -d yourdomain.com -d www.yourdomain.com

# Certbot автоматически обновит конфигурацию Nginx
# Сертификат будет автоматически обновляться
```

#### Шаг 7: Запуск приложения

```bash
cd /opt/brow_bot

# Инициализация данных (только первый раз)
docker-compose --profile init up init_data

# Запуск всех сервисов
docker-compose up -d

# Проверка статуса
docker-compose ps
docker-compose logs -f
```

#### Шаг 8: Настройка автозапуска

```bash
# Создайте systemd service для автозапуска Docker Compose
nano /etc/systemd/system/brow_bot.service
```

Вставьте:

```ini
[Unit]
Description=Brow Bot Docker Compose
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/opt/brow_bot
ExecStart=/usr/bin/docker compose up -d
ExecStop=/usr/bin/docker compose down
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
```

Активируйте сервис:

```bash
systemctl daemon-reload
systemctl enable brow_bot.service
systemctl start brow_bot.service
```

#### Шаг 9: Настройка в BotFather

1. Откройте [@BotFather](https://t.me/BotFather) в Telegram
2. Отправьте `/mybots`
3. Выберите вашего бота
4. Выберите "Bot Settings" → "Menu Button"
5. Выберите "Configure Menu Button"
6. Введите URL: `https://yourdomain.com`
7. Сохраните

#### Шаг 10: Проверка работы

1. Откройте бота в Telegram
2. Нажмите кнопку "🌐 Открыть приложение"
3. Mini App должен открыться

---

### Вариант 2: Railway.app (Простой деплой)

#### Шаг 1: Подготовка

1. Зарегистрируйтесь на [Railway.app](https://railway.app)
2. Подключите GitHub репозиторий

#### Шаг 2: Создание проекта

1. Создайте новый проект
2. Добавьте сервисы:
   - PostgreSQL (база данных)
   - Redis (кеш)
   - Web Service (ваше приложение)

#### Шаг 3: Настройка переменных окружения

В настройках каждого сервиса добавьте переменные из `.env`:

```env
BOT_TOKEN=your_bot_token
MASTER_TELEGRAM_ID=your_telegram_id
WEBAPP_URL=https://your-app.railway.app
DATABASE_URL=${{Postgres.DATABASE_URL}}
REDIS_URL=${{Redis.REDIS_URL}}
```

#### Шаг 4: Настройка деплоя

1. Для Web Service:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn webapp:app --host 0.0.0.0 --port $PORT`
   - Port: `8000`

2. Railway автоматически предоставит домен вида `your-app.railway.app`

#### Шаг 5: Настройка в BotFather

Используйте URL от Railway: `https://your-app.railway.app`

---

### Вариант 3: Render.com

#### Шаг 1: Подготовка

1. Зарегистрируйтесь на [Render.com](https://render.com)
2. Подключите GitHub репозиторий

#### Шаг 2: Создание сервисов

1. **PostgreSQL Database**:
   - Создайте новую PostgreSQL базу данных
   - Запишите Connection String

2. **Redis Instance**:
   - Создайте Redis instance
   - Запишите Internal Redis URL

3. **Web Service**:
   - Создайте новый Web Service
   - Подключите репозиторий
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn webapp:app --host 0.0.0.0 --port $PORT`

#### Шаг 3: Настройка переменных окружения

```env
BOT_TOKEN=your_bot_token
MASTER_TELEGRAM_ID=your_telegram_id
WEBAPP_URL=https://your-app.onrender.com
DATABASE_URL=<PostgreSQL Connection String>
REDIS_URL=<Redis Internal URL>
```

#### Шаг 4: Настройка в BotFather

Используйте URL от Render: `https://your-app.onrender.com`

---

### Вариант 4: Heroku (Устаревший, но работает)

#### Шаг 1: Установка Heroku CLI

```bash
# Установите Heroku CLI
# https://devcenter.heroku.com/articles/heroku-cli
```

#### Шаг 2: Подготовка проекта

Создайте файл `Procfile`:

```
web: uvicorn webapp:app --host 0.0.0.0 --port $PORT
worker: python run.py
```

Создайте файл `runtime.txt`:

```
python-3.11.0
```

#### Шаг 3: Деплой

```bash
# Логин в Heroku
heroku login

# Создайте приложение
heroku create your-app-name

# Добавьте PostgreSQL и Redis
heroku addons:create heroku-postgresql:mini
heroku addons:create heroku-redis:mini

# Установите переменные окружения
heroku config:set BOT_TOKEN=your_bot_token
heroku config:set MASTER_TELEGRAM_ID=your_telegram_id
heroku config:set WEBAPP_URL=https://your-app-name.herokuapp.com

# Деплой
git push heroku main
```

---

## 🔧 Полезные команды

### Мониторинг

```bash
# Логи всех сервисов
docker-compose logs -f

# Логи конкретного сервиса
docker-compose logs -f webapp
docker-compose logs -f bot

# Статус контейнеров
docker-compose ps

# Использование ресурсов
docker stats
```

### Обновление

```bash
# Остановить сервисы
docker-compose down

# Обновить код (если используете Git)
git pull

# Пересобрать и запустить
docker-compose up -d --build
```

### Резервное копирование БД

```bash
# Создать бэкап
docker-compose exec postgres pg_dump -U postgres brow_bot > backup.sql

# Восстановить из бэкапа
docker-compose exec -T postgres psql -U postgres brow_bot < backup.sql
```

---

## 🔒 Безопасность

### Рекомендации

1. **Измените пароли БД** в `.env`:
   ```env
   POSTGRES_PASSWORD=strong_random_password
   ```

2. **Настройте файрвол**:
   ```bash
   # Разрешить только необходимые порты
   ufw allow 22/tcp    # SSH
   ufw allow 80/tcp    # HTTP
   ufw allow 443/tcp   # HTTPS
   ufw enable
   ```

3. **Регулярно обновляйте систему**:
   ```bash
   apt update && apt upgrade -y
   ```

4. **Используйте сильные пароли** для всех сервисов

---

## 🐛 Решение проблем

### Mini App не открывается

1. Проверьте, что сервис запущен:
   ```bash
   docker-compose ps
   ```

2. Проверьте логи:
   ```bash
   docker-compose logs webapp
   ```

3. Проверьте доступность URL:
   ```bash
   curl https://yourdomain.com
   ```

4. Проверьте Nginx:
   ```bash
   nginx -t
   systemctl status nginx
   ```

### Ошибки подключения к БД

1. Проверьте, что PostgreSQL запущен:
   ```bash
   docker-compose ps postgres
   ```

2. Проверьте логи:
   ```bash
   docker-compose logs postgres
   ```

3. Проверьте переменные окружения:
   ```bash
   docker-compose exec webapp env | grep DATABASE_URL
   ```

### Проблемы с SSL

1. Проверьте сертификат:
   ```bash
   certbot certificates
   ```

2. Обновите сертификат вручную:
   ```bash
   certbot renew
   ```

---

## 📝 Чеклист деплоя

- [ ] Сервер настроен и обновлен
- [ ] Docker и Docker Compose установлены
- [ ] Домен настроен и указывает на сервер
- [ ] Nginx установлен и настроен
- [ ] SSL сертификат установлен
- [ ] `.env` файл настроен с правильными значениями
- [ ] Проект загружен на сервер
- [ ] Docker контейнеры запущены
- [ ] URL настроен в BotFather
- [ ] Mini App открывается в Telegram
- [ ] Все функции работают корректно

---

## 💡 Дополнительные советы

1. **Используйте мониторинг**: Настройте Uptime Robot или аналогичный сервис для отслеживания доступности

2. **Настройте логирование**: Используйте сервисы типа Logtail или Papertrail для централизованного логирования

3. **Автоматические бэкапы**: Настройте cron для регулярного резервного копирования БД

4. **CDN для статики**: Используйте Cloudflare для ускорения загрузки статических файлов

5. **Rate Limiting**: Настройте ограничение запросов в Nginx для защиты от DDoS

---

Удачи с деплоем! 🚀

