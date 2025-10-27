# 📁 handlers/real_trading.py
from tinkoff.invest import AsyncClient, OrderDirection, OrderType
from tinkoff.invest.constants import INVEST_GRPC_API_SANDBOX, INVEST_GRPC_API
from tinkoff.invest import Quotation, MoneyValue
from tinkoff.invest import InstrumentIdType
import logging
from tenacity import retry, stop_after_attempt, wait_exponential
from typing import Optional, Dict, Any
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

class RealTradeExecutor:
    def __init__(self, token: str, account_id: Optional[str] = None, use_sandbox: bool = True):
        self.token = token
        self.account_id = account_id
        self.use_sandbox = use_sandbox
        self.target = INVEST_GRPC_API_SANDBOX if use_sandbox else INVEST_GRPC_API
        
        if not self.token:
            raise ValueError("TINKOFF_TOKEN is required")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def execute_real_order(self, figi: str, operation: str, quantity: int, 
                               order_type: str = "market", price: Optional[float] = None) -> Dict[str, Any]:
        """Реальное исполнение ордера через Tinkoff API"""
        
        # Валидация входных данных
        if not self._validate_order_params(figi, operation, quantity, order_type, price):
            raise ValueError("Invalid order parameters")
        
        try:
            async with AsyncClient(self.token, target=self.target) as client:
                # Получаем account_id если не указан
                if not self.account_id:
                    accounts = await client.users.get_accounts()
                    if not accounts.accounts:
                        raise ValueError("No accounts available")
                    self.account_id = accounts.accounts[0].id
                
                # Преобразуем операцию в enum Tinkoff API
                direction = (OrderDirection.ORDER_DIRECTION_BUY 
                           if operation.upper() == "BUY" 
                           else OrderDirection.ORDER_DIRECTION_SELL)
                
                # Преобразуем тип ордера в enum Tinkoff API
                order_type_enum = (OrderType.ORDER_TYPE_LIMIT 
                                 if order_type.lower() == "limit" 
                                 else OrderType.ORDER_TYPE_MARKET)
                
                # Конвертируем цену в Quotation если указана
                price_quotation = None
                if price is not None:
                    price_quotation = self._float_to_quotation(price)
                
                logger.info(f"Executing order: {operation} {quantity} {figi} "
                           f"({order_type}, price: {price})")
                
                # Размещаем ордер
                response = await client.orders.post_order(
                    figi=figi,
                    quantity=quantity,
                    price=price_quotation,
                    direction=direction,
                    account_id=self.account_id,
                    order_type=order_type_enum,
                    order_id=self._generate_order_id()
                )
                
                result = {
                    "order_id": response.order_id,
                    "execution_report_status": str(response.execution_report_status),
                    "lots_requested": response.lots_requested,
                    "lots_executed": response.lots_executed,
                    "order_type": order_type,
                    "operation": operation
                }
                
                # Добавляем опциональные поля с безопасной проверкой
                optional_fields = [
                    'initial_order_price', 'executed_order_price', 'total_order_amount',
                    'initial_commission', 'executed_commission', 'service_commission'
                ]
                
                for field in optional_fields:
                    if hasattr(response, field):
                        field_value = getattr(response, field)
                        result[field] = self._money_value_to_float(field_value)
                
                logger.info(f"Order executed successfully: {result['order_id']} "
                           f"Status: {result['execution_report_status']}")
                
                return result
                
        except Exception as e:
            logger.error(f"Error executing order: {e}")
            raise
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def cancel_order(self, order_id: str) -> Dict[str, Any]:
        """Отмена ордера"""
        try:
            async with AsyncClient(self.token, target=self.target) as client:
                if not self.account_id:
                    accounts = await client.users.get_accounts()
                    self.account_id = accounts.accounts[0].id
                
                response = await client.orders.cancel_order(
                    account_id=self.account_id,
                    order_id=order_id
                )
                
                # Безопасное создание результата с проверкой атрибутов
                result = {
                    "message": "Order cancellation requested",
                    "order_id": order_id
                }
                
                # Пытаемся получить дополнительные данные если они есть
                if hasattr(response, 'time'):
                    # Конвертируем datetime в строку для JSON-совместимости
                    time_value = getattr(response, 'time')
                    if isinstance(time_value, datetime):
                        result["time"] = time_value.isoformat()
                    else:
                        result["time"] = str(time_value)
                
                logger.info(f"Order cancellation requested: {order_id}")
                return result
                
        except Exception as e:
            logger.error(f"Error cancelling order {order_id}: {e}")
            raise
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def get_portfolio(self) -> Dict[str, Any]:
        """Получение текущего портфеля"""
        try:
            async with AsyncClient(self.token, target=self.target) as client:
                if not self.account_id:
                    accounts = await client.users.get_accounts()
                    self.account_id = accounts.accounts[0].id
                
                portfolio = await client.operations.get_portfolio(account_id=self.account_id)
                
                portfolio_data = {
                    "total_amount_shares": self._money_value_to_float(portfolio.total_amount_shares),
                    "total_amount_bonds": self._money_value_to_float(portfolio.total_amount_bonds),
                    "total_amount_etf": self._money_value_to_float(portfolio.total_amount_etf),
                    "total_amount_currencies": self._money_value_to_float(portfolio.total_amount_currencies),
                    "total_amount_futures": self._money_value_to_float(portfolio.total_amount_futures),
                    "expected_yield": self._quotation_to_float(portfolio.expected_yield),
                    "positions": []
                }
                
                for position in portfolio.positions:
                    position_data = {
                        "figi": position.figi,
                        "instrument_type": position.instrument_type,
                        "quantity": self._quotation_to_float(position.quantity),
                        "average_price": self._money_value_to_float(position.average_position_price),
                        "expected_yield": self._money_value_to_float(position.expected_yield),
                    }
                    
                    # Добавляем опциональные поля с проверкой
                    optional_position_fields = [
                        'quantity_lots', 'current_nkd', 'average_position_price_pt',
                        'current_price', 'average_position_price_fifo'
                    ]
                    
                    for field in optional_position_fields:
                        if hasattr(position, field):
                            field_value = getattr(position, field)
                            if 'price' in field or 'nkd' in field or 'yield' in field:
                                position_data[field] = self._money_value_to_float(field_value)
                            else:
                                position_data[field] = self._quotation_to_float(field_value)
                    
                    portfolio_data["positions"].append(position_data)
                
                return portfolio_data
                
        except Exception as e:
            logger.error(f"Error getting portfolio: {e}")
            raise
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def get_market_data(self, figi: str) -> Dict[str, Any]:
        """Получение рыночных данных по инструменту"""
        try:
            async with AsyncClient(self.token, target=self.target) as client:
                order_book = await client.market_data.get_order_book(figi=figi, depth=1)
                
                # Основные поля которые всегда есть
                market_data = {
                    "figi": figi,
                    "depth": order_book.depth,
                    "bids": [self._quotation_to_float(bid.price) for bid in order_book.bids],
                    "asks": [self._quotation_to_float(ask.price) for ask in order_book.asks],
                    "last_price": self._quotation_to_float(order_book.last_price),
                    "close_price": self._quotation_to_float(order_book.close_price),
                    "limit_up": self._quotation_to_float(order_book.limit_up),
                    "limit_down": self._quotation_to_float(order_book.limit_down),
                }
                
                # Опциональные поля с проверкой
                optional_fields = [
                    'trade_status', 'min_price_increment', 'face_value', 'last_price_ts'
                ]
                
                for field in optional_fields:
                    if hasattr(order_book, field):
                        field_value = getattr(order_book, field)
                        if field in ['min_price_increment', 'face_value']:
                            market_data[field] = self._quotation_to_float(field_value)
                        elif isinstance(field_value, datetime):
                            # Конвертируем datetime в строку
                            market_data[field] = field_value.isoformat()
                        else:
                            market_data[field] = field_value
                
                return market_data
                
        except Exception as e:
            logger.error(f"Error getting market data for {figi}: {e}")
            raise
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def get_instrument_info(self, figi: str) -> Dict[str, Any]:
        """Получение информации об инструменте"""
        try:
            async with AsyncClient(self.token, target=self.target) as client:
                # Используем правильный enum для типа ID
                instrument = await client.instruments.get_instrument_by(
                    id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_FIGI, 
                    id=figi
                )
                
                if not instrument.instrument:
                    raise ValueError(f"Instrument with FIGI {figi} not found")
                
                instr = instrument.instrument
                info = {
                    "figi": instr.figi,
                    "ticker": instr.ticker,
                    "class_code": instr.class_code,
                    "isin": instr.isin,
                    "currency": instr.currency,
                    "name": instr.name,
                    "exchange": instr.exchange,
                    "country_of_risk": instr.country_of_risk,
                    "country_of_risk_name": instr.country_of_risk_name,
                    "instrument_type": instr.instrument_type,
                    "instrument_kind": instr.instrument_kind,
                    "api_trade_available_flag": instr.api_trade_available_flag,
                    "for_iis_flag": instr.for_iis_flag,
                    "first_1min_candle_date": self._convert_date(instr.first_1min_candle_date),
                    "first_1day_candle_date": self._convert_date(instr.first_1day_candle_date),
                    "short_enabled_flag": instr.short_enabled_flag,
                    "otc_flag": instr.otc_flag,
                    "buy_available_flag": instr.buy_available_flag,
                    "sell_available_flag": instr.sell_available_flag,
                    "min_price_increment": self._quotation_to_float(instr.min_price_increment),
                    "lot": instr.lot,
                }
                
                # Опциональные поля с проверкой
                optional_fields = ['dshort', 'dlong', 'dlong_min', 'nominal']
                
                for field in optional_fields:
                    if hasattr(instr, field):
                        field_value = getattr(instr, field)
                        if field == 'nominal':
                            info[field] = self._money_value_to_float(field_value)
                        else:
                            info[field] = self._quotation_to_float(field_value)
                
                return info
                
        except Exception as e:
            logger.error(f"Error getting instrument info for {figi}: {e}")
            raise
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def get_current_prices(self, figi_list: list) -> Dict[str, float]:
        """Получение текущих цен для списка инструментов"""
        try:
            async with AsyncClient(self.token, target=self.target) as client:
                prices = {}
                for figi in figi_list:
                    try:
                        order_book = await client.market_data.get_order_book(figi=figi, depth=1)
                        prices[figi] = self._quotation_to_float(order_book.last_price)
                    except Exception as e:
                        logger.warning(f"Could not get price for {figi}: {e}")
                        prices[figi] = 0.0
                
                return prices
        except Exception as e:
            logger.error(f"Error getting current prices: {e}")
            return {}
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def get_orders(self) -> Dict[str, Any]:
        """Получение списка активных ордеров"""
        try:
            async with AsyncClient(self.token, target=self.target) as client:
                if not self.account_id:
                    accounts = await client.users.get_accounts()
                    self.account_id = accounts.accounts[0].id
                
                orders = await client.orders.get_orders(account_id=self.account_id)
                
                orders_list = []
                for order in orders.orders:
                    order_data = {
                        "order_id": order.order_id,
                        "figi": order.figi,
                        "direction": str(order.direction),
                        "order_type": str(order.order_type),
                        "quantity": order.lots_requested,
                        "executed_quantity": order.lots_executed,
                        "price": self._money_value_to_float(order.initial_order_price),
                        "status": str(order.execution_report_status)
                    }
                    orders_list.append(order_data)
                
                return {"orders": orders_list}
                
        except Exception as e:
            logger.error(f"Error getting orders: {e}")
            return {"orders": []}
    
    def _validate_order_params(self, figi: str, operation: str, quantity: int, 
                             order_type: str, price: Optional[float]) -> bool:
        """Валидация параметров ордера"""
        if not figi or not isinstance(figi, str) or len(figi) == 0:
            return False
        
        if operation.upper() not in ["BUY", "SELL"]:
            return False
        
        if not isinstance(quantity, int) or quantity <= 0:
            return False
        
        if order_type.lower() not in ["market", "limit"]:
            return False
        
        if order_type.lower() == "limit" and (price is None or price <= 0):
            return False
        
        return True
    
    def _generate_order_id(self) -> str:
        """Генерация уникального ID для ордера"""
        import uuid
        return str(uuid.uuid4())
    
    def _float_to_quotation(self, value: float) -> Quotation:
        """Конвертация float в Quotation"""
        units = int(value)
        nano = int((value - units) * 1e9)
        return Quotation(units=units, nano=nano)
    
    def _quotation_to_float(self, quotation) -> float:
        """Конвертация Quotation в float"""
        if quotation is None:
            return 0.0
        if hasattr(quotation, 'units') and hasattr(quotation, 'nano'):
            return quotation.units + quotation.nano / 1e9
        return 0.0
    
    def _money_value_to_float(self, money_value) -> float:
        """Конвертация MoneyValue в float"""
        if money_value is None:
            return 0.0
        if hasattr(money_value, 'units') and hasattr(money_value, 'nano'):
            return money_value.units + money_value.nano / 1e9
        return 0.0
    
    def _convert_date(self, date_value) -> str:
        """Конвертация даты в строку для JSON-совместимости"""
        if date_value is None:
            return ""
        if isinstance(date_value, datetime):
            return date_value.isoformat()
        return str(date_value)

# Фабричная функция для создания исполнителя
async def create_trade_executor(use_sandbox: Optional[bool] = None) -> RealTradeExecutor:
    """Создание экземпляра исполнителя с настройками из .env"""
    token = os.getenv("TINKOFF_TOKEN")
    if not token:
        raise ValueError("TINKOFF_TOKEN not found in environment variables")
    
    if use_sandbox is None:
        use_sandbox = os.getenv("USE_SANDBOX", "true").lower() == "true"
    
    return RealTradeExecutor(token=token, use_sandbox=use_sandbox)

# Глобальный экземпляр для использования в приложении
_trade_executor = None

async def get_trade_executor() -> RealTradeExecutor:
    """Получение глобального экземпляра исполнителя"""
    global _trade_executor
    if _trade_executor is None:
        _trade_executor = await create_trade_executor()
    return _trade_executor