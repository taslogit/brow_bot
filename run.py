"""
Скрипт для запуска бота
"""
import asyncio
import sys
from bot import main

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nБот остановлен пользователем")
        sys.exit(0)
    except Exception as e:
        print(f"Ошибка запуска бота: {e}")
        sys.exit(1)



