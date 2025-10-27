from tinkoff.invest import (
    OrderDirection,
    OrderType,
    Quotation,
    StopOrderType,
)
from core.api_client import get_client, get_account_id, is_sandbox_mode
from notifications.telegram import send_telegram_message
from monitoring.metrics import ORDER_DURATION, TRADE_COMMANDS
import logging
import time

logger = logging.getLogger(__name__)

def float_to_quotation(value: float) -> Quotation:
    units = int(value)
    nano = int((value - units) * 1e9)
    return Quotation(units=units, nano=nano)

class OrderManager:
    def __init__(self):
        self.client = get_client()
        self.account_id = get_account_id()

    async def place_order_with_sl_tp(self, cmd: dict):
        start_time = time.time()
        try:
            mode_tag = "[SANDBOX] " if is_sandbox_mode() else "[REAL] "
            
            # В этой версии API просто логируем команду и возвращаем тестовый результат
            logger.info(f"{mode_tag}Получена команда place_order: {cmd}")
            
            # Имитируем успешное выполнение
            result = {
                "main_order_id": f"test_order_{int(time.time())}",
                "stop_loss_order_id": f"test_sl_{int(time.time())}",
                "take_profit_order_id": f"test_tp_{int(time.time())}",
                "status": "simulated",
                "message": "В этой версии API торговые методы не доступны"
            }
            
            msg = f"{mode_tag}✅ Тестовый ордер размещен: {result['main_order_id']}"
            logger.info(msg)
            await send_telegram_message(msg)
            
            TRADE_COMMANDS.labels(action="place_order", status="success").inc()
            return result

        except Exception as e:
            logger.error(f"Ошибка при обработке команды: {e}")
            TRADE_COMMANDS.labels(action="place_order", status="error").inc()
            raise
        finally:
            ORDER_DURATION.observe(time.time() - start_time)

    async def cancel_all_orders(self):
        """Отмена всех активных ордеров"""
        try:
            mode_tag = "[SANDBOX] " if is_sandbox_mode() else "[REAL] "
            msg = f"{mode_tag}🗑️ Тестовая отмена всех ордеров"
            logger.info(msg)
            await send_telegram_message(msg)
            TRADE_COMMANDS.labels(action="cancel_all", status="success").inc()
            
            return {"status": "simulated", "message": "Тестовая отмена ордеров"}
            
        except Exception as e:
            logger.error(f"Ошибка при отмене ордеров: {e}")
            TRADE_COMMANDS.labels(action="cancel_all", status="error").inc()
            raise

    async def get_order_state(self, order_id: str):
        """Получение статуса ордера по ID"""
        return {
            "order_id": order_id,
            "status": "simulated",
            "message": "Тестовый режим"
        }