# 📤 Загрузка проекта на GitHub

## Вариант 1: Через веб-интерфейс GitHub (БЕЗ Git) - Самый простой!

### Шаг 1: Создайте репозиторий на GitHub

1. Откройте https://github.com
2. Войдите в свой аккаунт
3. Нажмите **"+"** в правом верхнем углу → **"New repository"**
4. Заполните:
   - **Repository name**: `brow-bot` (или любое другое имя)
   - **Description**: `Telegram бот для мастера по бровям с Mini App`
   - **Visibility**: Public (или Private, если хотите)
   - **НЕ** ставьте галочки на "Add a README file", "Add .gitignore", "Choose a license"
5. Нажмите **"Create repository"**

### Шаг 2: Загрузите файлы через веб-интерфейс

1. На странице нового репозитория найдите кнопку **"uploading an existing file"**
2. Или перейдите по ссылке: `https://github.com/ваш-username/brow-bot/upload`

3. Перетащите ВСЕ файлы из папки `H:\brow_bot` в окно браузера

**ВАЖНО: НЕ загружайте:**
- ❌ `.env` файл (если есть) - содержит секретные данные
- ❌ Папку `logs/` - логи не нужны в репозитории
- ❌ `__pycache__/` - кеш Python
- ❌ `.venv/` или `venv/` - виртуальное окружение

4. Внизу страницы введите:
   - **Commit message**: `Initial commit`
   - Нажмите **"Commit changes"**

### Готово! 🎉

Теперь ваш проект на GitHub и готов к деплою на Railway!

---

## Вариант 2: Через Git (если установлен)

### Шаг 1: Установите Git (если не установлен)

Скачайте с https://git-scm.com/download/win

### Шаг 2: Создайте репозиторий на GitHub

1. Откройте https://github.com
2. Создайте новый репозиторий (как в Варианте 1)
3. **НЕ** инициализируйте с README

### Шаг 3: Инициализируйте Git в проекте

Откройте PowerShell или CMD в папке проекта:

```powershell
cd H:\brow_bot

# Инициализация Git
git init

# Добавление всех файлов
git add .

# Первый коммит
git commit -m "Initial commit"

# Добавление удаленного репозитория (замените на ваш URL)
git remote add origin https://github.com/ваш-username/brow-bot.git

# Загрузка на GitHub
git branch -M main
git push -u origin main
```

---

## Вариант 3: Через GitHub Desktop (Визуальный интерфейс)

### Шаг 1: Установите GitHub Desktop

Скачайте с https://desktop.github.com/

### Шаг 2: Создайте репозиторий

1. В GitHub Desktop: **File** → **New Repository**
2. Заполните:
   - **Name**: `brow-bot`
   - **Local Path**: `H:\brow_bot`
   - **Git ignore**: Python
3. Нажмите **"Create Repository"**

### Шаг 3: Опубликуйте на GitHub

1. Нажмите **"Publish repository"**
2. Выберите аккаунт GitHub
3. Нажмите **"Publish Repository"**

---

## ✅ После загрузки

1. **Проверьте**, что все файлы загружены
2. **Убедитесь**, что `.env` НЕ загружен (он в .gitignore)
3. **Перейдите** к деплою на Railway (см. `railway-setup.md`)

---

## 🔒 Безопасность

**ВАЖНО:** Убедитесь, что `.env` файл НЕ загружен на GitHub!

Если случайно загрузили:
1. Удалите `.env` из репозитория
2. Смените `BOT_TOKEN` в BotFather
3. Обновите `.env` локально

---

## 📝 Что должно быть в репозитории

✅ **Должно быть:**
- Все `.py` файлы
- `requirements.txt`
- `docker-compose.yml`
- `Dockerfile`
- `README.md`
- `env.example` (НЕ `.env`!)
- Все папки: `handlers/`, `static/`, `templates/`
- Конфигурационные файлы

❌ **НЕ должно быть:**
- `.env` (секретные данные)
- `logs/` (логи)
- `__pycache__/` (кеш)
- `venv/` или `.venv/` (виртуальное окружение)
- `.DS_Store` (Mac)
- `Thumbs.db` (Windows)

---

Удачи! 🚀

