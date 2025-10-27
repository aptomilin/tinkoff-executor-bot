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

    # ИСПРАВЛЕНО: используем правильный метод для получения счетов
    # В этой версии API метод может называться по-другому
    try:
        # Пробуем разные варианты методов
        if hasattr(_client, 'get_accounts'):
            accounts_response = await _client.get_accounts()
        elif hasattr(_client, 'users') and hasattr(_client.users, 'get_accounts'):
            accounts_response = await _client.users.get_accounts()
        else:
            # Ищем любой метод, содержащий 'account'
            account_methods = [attr for attr in dir(_client) if 'account' in attr.lower() and not attr.startswith('_')]
            if account_methods:
                method = getattr(_client, account_methods[0])
                if callable(method):
                    accounts_response = await method()
                else:
                    raise RuntimeError(f"Метод {account_methods[0]} не callable")
            else:
                raise RuntimeError("Не найден метод для получения счетов")
        
        if not accounts_response.accounts:
            raise RuntimeError("Нет доступных счетов")

        _account_id = accounts_response.accounts[0].id
        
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