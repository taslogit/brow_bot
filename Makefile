.PHONY: help build up down restart logs init clean backup restore

help:
	@echo "Доступные команды:"
	@echo "  make build     - Собрать Docker образы"
	@echo "  make up        - Запустить все сервисы"
	@echo "  make down      - Остановить все сервисы"
	@echo "  make restart   - Перезапустить бота"
	@echo "  make logs      - Показать логи бота"
	@echo "  make init      - Инициализировать данные (услуги, рабочие часы)"
	@echo "  make clean     - Удалить контейнеры и volumes"
	@echo "  make backup    - Создать резервную копию БД"
	@echo "  make restore   - Восстановить БД из backup.sql"
	@echo "  make ps        - Показать статус сервисов"

build:
	docker-compose build

up:
	docker-compose up -d

down:
	docker-compose down

restart:
	docker-compose restart bot

logs:
	docker-compose logs -f bot

init:
	docker-compose run --rm init_data

clean:
	docker-compose down -v
	@echo "Все контейнеры и данные удалены"

backup:
	docker-compose exec postgres pg_dump -U postgres brow_bot > backup_$(shell date +%Y%m%d_%H%M%S).sql
	@echo "Резервная копия создана"

restore:
	@if [ ! -f backup.sql ]; then \
		echo "Файл backup.sql не найден"; \
		exit 1; \
	fi
	docker-compose exec -T postgres psql -U postgres brow_bot < backup.sql
	@echo "БД восстановлена из backup.sql"

ps:
	docker-compose ps

# Для первого запуска
first-run: build up init
	@echo "✅ Проект запущен! Проверьте логи: make logs"
	@echo "📝 Не забудьте настроить .env файл с вашими данными"


