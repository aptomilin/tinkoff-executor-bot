import asyncio
import logging
from config.settings import settings

logger = logging.getLogger(__name__)

_monitoring_task = None

async def start_order_monitoring():
    global _monitoring_task
    if _monitoring_task is None:
        _monitoring_task = asyncio.create_task(_monitor_loop())
        logger.info("🚀 Тестовый мониторинг ордеров запущен")

async def stop_order_monitoring():
    global _monitoring_task
    if _monitoring_task:
        _monitoring_task.cancel()
        try:
            await _monitoring_task
        except asyncio.CancelledError:
            logger.info("Мониторинг ордеров остановлен")
        _monitoring_task = None

async def register_order_for_monitoring(order_id: str):
    logger.debug(f"Тестовая регистрация ордера для мониторинга: {order_id}")

async def _monitor_loop():
    mode_tag = "[SANDBOX] " if settings.USE_SANDBOX else "[REAL] "

    logger.info(f"{mode_tag}Запуск тестового цикла мониторинга")

    while True:
        try:
            # Тестовый мониторинг - просто логируем работу
            logger.debug(f"{mode_tag}Мониторинг активен (тестовый режим)")
            await asyncio.sleep(30)  # Проверка каждые 30 секундов
            
        except Exception as e:
            logger.error(f"Ошибка в мониторинге ордеров: {e}")
            await asyncio.sleep(10)