# 🚀 НАЧНИТЕ ЗДЕСЬ!

## Быстрый старт вашего Telegram бота

---

## ⚡ Самый быстрый способ (3 шага)

### 1️⃣ Получите токены

#### Токен бота:
- Откройте [@BotFather](https://t.me/BotFather)
- Отправьте `/newbot` и следуйте инструкциям
- **Скопируйте токен**

#### Ваш Telegram ID:
- Откройте [@userinfobot](https://t.me/userinfobot)
- Отправьте `/start`
- **Скопируйте ID**

### 2️⃣ Создайте файл .env

**Windows:**
```bash
copy env.example .env
notepad .env
```

**Linux/Mac:**
```bash
cp env.example .env
nano .env
```

Укажите в файле:
```env
BOT_TOKEN=ваш_токен_от_BotFather
MASTER_TELEGRAM_ID=ваш_id
```

### 3️⃣ Запустите!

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

## ✅ Готово!

Откройте вашего бота в Telegram и отправьте `/start`

---

## 📚 Дополнительная информация

### Нужна помощь с установкой?
→ [INSTALLATION.md](INSTALLATION.md) - Подробная инструкция

### Хотите узнать все команды Docker?
→ [DOCKER_COMMANDS.md](DOCKER_COMMANDS.md) - Шпаргалка

### Нужна полная документация?
→ [README.md](README.md) - Основная документация
→ [DOCKER_README.md](DOCKER_README.md) - Docker документация

### Что-то пошло не так?
→ [DOCKER_README.md#решение-проблем](DOCKER_README.md#-решение-проблем)

---

## 🎯 Полезные команды

```bash
# Посмотреть логи
docker-compose logs -f bot

# Остановить бота
docker-compose down

# Перезапустить
docker-compose restart bot

# Проверить статус
docker-compose ps
```

---

## 🌟 Что умеет ваш бот?

✅ Онлайн запись клиентов 24/7
✅ Автоматические напоминания
✅ Система отзывов со скидками
✅ Реферальная программа
✅ Уведомления для мастера
✅ Статистика и аналитика
✅ Управление услугами
✅ Заметки о клиентах

---

**Удачи! 🎉**

*Если нужна помощь - смотрите [INSTALLATION.md](INSTALLATION.md)*


