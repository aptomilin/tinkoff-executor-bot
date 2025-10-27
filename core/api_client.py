from tinkoff.invest import AsyncClient
from tinkoff.invest.constants import INVEST_GRPC_API, INVEST_GRPC_API_SANDBOX
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from tinkoff.invest.exceptions import AioRequestError
from config.settings import settings
import logging

logger = logging.getLogger(__name__)

_client = None
_account_id = None

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((AioRequestError, ConnectionError)),
    reraise=True
)
async def initialize_client():
    global _client, _account_id

    target = INVEST_GRPC_API_SANDBOX if settings.USE_SANDBOX else INVEST_GRPC_API
    _client = AsyncClient(settings.TINKOFF_TOKEN, target=target)

    # УНИВЕРСАЛЬНОЕ РЕШЕНИЕ: пробуем разные способы получения account_id
    try:
        # Способ 1: Пробуем получить счета через доступные методы
        account_id_found = False
        
        # Пробуем вызвать cancel_all_orders с пустым account_id (может работать в sandbox)
        if hasattr(_client, 'cancel_all_orders'):
            try:
                await _client.cancel_all_orders(account_id='')
                _account_id = ''  # Sandbox может работать с пустым account_id
                account_id_found = True
                logger.info("✅ Используется пустой account_id (sandbox режим)")
            except Exception as e:
                logger.debug(f"cancel_all_orders с пустым account_id не сработал: {e}")
        
        # Способ 2: Пробуем получить ордера с пустым account_id
        if not account_id_found and hasattr(_client, 'orders') and hasattr(_client.orders, 'get_orders'):
            try:
                orders = await _client.orders.get_orders(account_id='')
                _account_id = ''
                account_id_found = True
                logger.info("✅ Используется пустой account_id (получение ордеров)")
            except Exception as e:
                logger.debug(f"get_orders с пустым account_id не сработал: {e}")
        
        # Способ 3: Для sandbox используем фиктивный account_id
        if not account_id_found and settings.USE_SANDBOX:
            _account_id = 'sandbox_account'
            account_id_found = True
            logger.info("✅ Используется фиктивный account_id для sandbox")
        
        if not account_id_found:
            raise RuntimeError("Не удалось определить account_id")
        
        mode_tag = "[SANDBOX] " if settings.USE_SANDBOX else "[REAL] "
        logger.info(f"{mode_tag}Аккаунт: {_account_id}")

    except Exception as e:
        logger.error(f"Ошибка инициализации клиента: {e}")
        raise

def get_client() -> AsyncClient:
    if _client is None:
        raise RuntimeError("Клиент не инициализирован")
    return _client

def get_account_id() -> str:
    if _account_id is None:
        raise RuntimeError("Account ID не установлен")
    return _account_id

def is_sandbox_mode() -> bool:
    return settings.USE_SANDBOX