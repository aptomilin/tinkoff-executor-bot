from core.order_manager import OrderManager
from config.settings import settings
import logging

logger = logging.getLogger(__name__)

async def handle_command(cmd: dict):
    action = cmd.get("action")
    logger.info(f"Received command: {action}")

    if action == "place_order":
        om = OrderManager()
        result = await om.place_order_with_sl_tp(cmd)
        return result

    elif action == "cancel_all":
        om = OrderManager()
        result = await om.cancel_all_orders()
        return result

    else:
        raise ValueError(f"Unknown action: {action}")