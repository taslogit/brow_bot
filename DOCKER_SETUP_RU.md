# 🐳 Docker Setup - Полная Готовность! ✅

## 🎉 Поздравляю!

Ваш проект **полностью подготовлен** для запуска в Docker!

---

## 📦 Что было сделано

### ✅ Созданы файлы Docker:
- ✅ `Dockerfile` - образ для бота
- ✅ `docker-compose.yml` - оркестрация PostgreSQL + Redis + Bot
- ✅ `.dockerignore` - оптимизация сборки
- ✅ `.gitignore` - защита .env от попадания в Git

### ✅ Созданы скрипты запуска:
- ✅ `docker-start.bat` / `docker-start.sh` - автозапуск с проверками
- ✅ `docker-stop.bat` / `docker-stop.sh` - остановка
- ✅ `docker-logs.bat` / `docker-logs.sh` - просмотр логов
- ✅ `Makefile` - команды make для удобства

### ✅ Создана документация:
- ✅ `START_HERE.md` - **НАЧНИТЕ ОТСЮДА!** ⭐
- ✅ `INSTALLATION.md` - полная инструкция установки
- ✅ `DOCKER_README.md` - подробная Docker документация
- ✅ `DOCKER_COMMANDS.md` - шпаргалка по командам
- ✅ `DOCKER_FILES_OVERVIEW.md` - обзор всех файлов
- ✅ `env.example` - шаблон переменных окружения
- ✅ Обновлены `README.md` и `QUICKSTART.md`

---

## 🚀 Как запустить (3 простых шага)

### Шаг 1: Получите токены

1. **Токен бота** от [@BotFather](https://t.me/BotFather):
   - Отправьте `/newbot`
   - Следуйте инструкциям
   - Скопируйте токен

2. **Ваш Telegram ID** от [@userinfobot](https://t.me/userinfobot):
   - Отправьте `/start`
   - Скопируйте ID

### Шаг 2: Создайте .env файл

```bash
# Windows
copy env.example .env

# Linux/Mac
cp env.example .env
```

Откройте `.env` и укажите:
```env
BOT_TOKEN=ваш_токен
MASTER_TELEGRAM_ID=ваш_id
```

### Шаг 3: Запустите!

**Windows:**
```bash
docker-start.bat
```

**Linux/Mac:**
```bash
chmod +x docker-start.sh
./docker-start.sh
```

---

## ✅ Проверка

После запуска:

1. **Проверьте статус:**
```bash
docker-compose ps
```

2. **Посмотрите логи:**
```bash
docker-compose logs -f bot
```

3. **Откройте бота в Telegram** и отправьте `/start`

4. **Откройте панель мастера:** отправьте `/master`

---

## 📚 С чего начать?

### 👉 Первый раз запускаете?
Откройте: **[START_HERE.md](START_HERE.md)**

### 📖 Нужна подробная инструкция?
Откройте: **[INSTALLATION.md](INSTALLATION.md)**

### 🐳 Хотите изучить Docker команды?
Откройте: **[DOCKER_COMMANDS.md](DOCKER_COMMANDS.md)**

### 📕 Нужна вся информация о Docker?
Откройте: **[DOCKER_README.md](DOCKER_README.md)**

---

## 🎯 Основные команды

```bash
# Запуск
docker-compose up -d

# Остановка
docker-compose down

# Логи
docker-compose logs -f bot

# Статус
docker-compose ps

# Перезапуск бота
docker-compose restart bot

# Инициализация данных
docker-compose run --rm init_data

# Backup БД
docker-compose exec postgres pg_dump -U postgres brow_bot > backup.sql
```

---

## 🔧 Структура проекта

```
brow_bot/
├── 📄 START_HERE.md           ⭐ НАЧНИТЕ ОТСЮДА
├── 📄 INSTALLATION.md         📘 Полная инструкция
├── 📄 DOCKER_README.md        📗 Docker документация
├── 📄 DOCKER_COMMANDS.md      📙 Шпаргалка команд
│
├── 🐳 Dockerfile              Docker образ
├── 🐳 docker-compose.yml      Оркестрация сервисов
├── 🐳 .dockerignore           Исключения сборки
│
├── 🚀 docker-start.bat        Запуск (Windows)
├── 🚀 docker-start.sh         Запуск (Linux/Mac)
├── 🛑 docker-stop.bat         Остановка (Windows)
├── 🛑 docker-stop.sh          Остановка (Linux/Mac)
├── 📊 docker-logs.bat         Логи (Windows)
├── 📊 docker-logs.sh          Логи (Linux/Mac)
│
├── ⚙️  env.example             Шаблон .env
├── ⚙️  .env                    Ваши настройки (создать!)
│
└── 📚 requirements.txt        Python зависимости
```

---

## 🌟 Что умеет бот

### Для клиентов:
- ✅ Онлайн запись 24/7
- ✅ Выбор услуги, даты и времени
- ✅ Автоматические напоминания
- ✅ Каталог услуг с ценами
- ✅ Отзывы (с скидкой за отзыв)
- ✅ Реферальная программа (скидки за приглашенных друзей)
- ✅ Личный профиль и история

### Для мастера:
- ✅ Уведомления о записях/отменах/отзывах
- ✅ Просмотр всех записей
- ✅ Управление записями
- ✅ Заметки о клиентах
- ✅ Статистика и аналитика
- ✅ Умные подсказки
- ✅ Управление услугами и ценами

---

## 📊 Что внутри Docker Compose

### 3 сервиса:

1. **PostgreSQL** (База данных)
   - Порт: 5432
   - База: brow_bot
   - Пользователь: postgres

2. **Redis** (Кеш)
   - Порт: 6379

3. **Bot** (Telegram бот)
   - Зависит от PostgreSQL и Redis
   - Автоматический перезапуск
   - Логи в папке `logs/`

### Volumes (постоянное хранилище):
- `postgres_data` - данные БД
- `redis_data` - данные Redis

**Важно:** При `docker-compose down` данные НЕ удаляются!

---

## 🐛 Что делать если...

### Бот не запускается

```bash
# Проверьте логи
docker-compose logs bot

# Проверьте статус
docker-compose ps

# Перезапустите
docker-compose restart bot
```

### Ошибки базы данных

```bash
# Проверьте PostgreSQL
docker-compose exec postgres pg_isready -U postgres

# Пересоздайте контейнеры
docker-compose down
docker-compose up -d
```

### Порты заняты

Измените порты в `docker-compose.yml`:
```yaml
postgres:
  ports:
    - "15432:5432"  # Вместо 5432
```

### Полная переустановка

```bash
# Удалить всё
docker-compose down -v

# Пересобрать
docker-compose build --no-cache

# Запустить
docker-compose up -d

# Инициализировать
docker-compose run --rm init_data
```

---

## 💡 Полезные советы

### 1. Всегда проверяйте логи
```bash
docker-compose logs -f bot
```

### 2. Делайте backup перед обновлениями
```bash
docker-compose exec postgres pg_dump -U postgres brow_bot > backup_$(date +%Y%m%d).sql
```

### 3. Не коммитьте .env в Git
Файл `.gitignore` уже настроен, но будьте внимательны!

### 4. Используйте скрипты для удобства
- `docker-start.bat/.sh` - запуск с проверками
- `docker-logs.bat/.sh` - быстрый просмотр логов

### 5. Изучите Makefile (Linux/Mac/Windows с Make)
```bash
make help  # Все доступные команды
```

---

## 🎓 Следующие шаги

### 1. Первый запуск

✅ Получите токены
✅ Создайте .env
✅ Запустите бота
✅ Откройте в Telegram

### 2. Настройка

✅ Откройте `/master` в боте
✅ Настройте услуги и цены
✅ Проверьте рабочие часы
✅ Протестируйте запись

### 3. Запуск в работу

✅ Поделитесь ботом с клиентами
✅ Разместите ссылку в соцсетях
✅ Создайте QR-код для визиток
✅ Начните принимать записи!

---

## 📖 Документация

| Файл | Описание | Когда читать |
|------|----------|--------------|
| [START_HERE.md](START_HERE.md) | Быстрый старт | Первым делом! |
| [INSTALLATION.md](INSTALLATION.md) | Полная установка | При установке |
| [DOCKER_README.md](DOCKER_README.md) | Docker детально | Для изучения |
| [DOCKER_COMMANDS.md](DOCKER_COMMANDS.md) | Шпаргалка | Держите под рукой |
| [README.md](README.md) | О проекте | Общая информация |
| [QUICKSTART.md](QUICKSTART.md) | Краткий старт | Альтернатива |

---

## ✅ Чеклист готовности

Перед запуском убедитесь:

- [ ] Docker установлен и запущен
- [ ] Получен BOT_TOKEN от @BotFather
- [ ] Получен MASTER_TELEGRAM_ID от @userinfobot
- [ ] Создан файл .env
- [ ] В .env указаны токены
- [ ] Запущен docker-compose up -d
- [ ] Выполнена инициализация данных
- [ ] Бот отвечает в Telegram на /start
- [ ] Панель мастера открывается по /master

---

## 🎉 Готово!

Ваш бот готов к работе!

### Нужна помощь?

1. 📖 Читайте [START_HERE.md](START_HERE.md)
2. 📘 Изучите [INSTALLATION.md](INSTALLATION.md)
3. 📗 Смотрите [DOCKER_README.md](DOCKER_README.md)
4. 📙 Используйте [DOCKER_COMMANDS.md](DOCKER_COMMANDS.md)

---

## 🙏 Спасибо!

Спасибо за использование этого проекта!

**Удачи с вашим Telegram ботом! 🚀**

---

*Все зависимости установлены, Docker настроен, документация готова. Просто запустите и пользуйтесь!*


