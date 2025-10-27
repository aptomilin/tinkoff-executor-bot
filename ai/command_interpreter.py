# 📁 tinkoff-executor-bot/ai/command_interpreter.py
from typing import Dict, List, Optional
from dataclasses import dataclass
import logging
from enum import Enum
from .deepseek_gateway import TradingSignal, TradingAction, DeepSeekTradingGateway

logger = logging.getLogger(__name__)

class CommandPriority(Enum):
    LOW = "LOW"
    NORMAL = "NORMAL" 
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

@dataclass
class ExecutedCommand:
    signal: TradingSignal
    success: bool
    execution_data: Dict
    timestamp: str
    error_message: Optional[str] = None

class AICommandInterpreter:
    def __init__(self, deepseek_gateway: DeepSeekTradingGateway):
        self.gateway = deepseek_gateway
        self.command_history: List[ExecutedCommand] = []
        
        # Конфигурация интерпретатора
        self.min_confidence = 0.7  # Минимальная уверенность для исполнения
        self.max_position_size = 0.1  # Макс. доля от портфеля на одну позицию
        
    async def process_market_situation(self, portfolio: Dict, market_data: Dict, 
                                    risk_limits: Dict) -> TradingSignal:
        """Обработка рыночной ситуации и получение команды от AI"""
        
        context = MarketContext(
            portfolio=portfolio,
            market_data=market_data,
            risk_limits=risk_limits,
            recent_trades=self._get_recent_trades()
        )
        
        # Получаем сигнал от AI
        signal = await self.gateway.get_trading_signal(context)
        
        # Валидация сигнала
        if not self._validate_signal(signal, portfolio, risk_limits):
            logger.warning(f"Сигнал не прошел валидацию: {signal}")
            return self._get_hold_signal("Сигнал не прошел валидацию")
        
        logger.info(f"AI сигнал получен: {signal.action} {signal.instrument} "
                   f"(confidence: {signal.confidence:.2f})")
        
        return signal
    
    def _validate_signal(self, signal: TradingSignal, portfolio: Dict, 
                        risk_limits: Dict) -> bool:
        """Валидация торгового сигнала"""
        
        # Проверка уверенности
        if signal.confidence < self.min_confidence:
            logger.warning(f"Низкая уверенность: {signal.confidence}")
            return False
            
        # Проверка действия HOLD (всегда валидно)
        if signal.action == TradingAction.HOLD:
            return True
            
        # Проверка инструмента
        if not signal.instrument or signal.instrument not in portfolio.get("allowed_instruments", []):
            logger.warning(f"Инструмент не разрешен: {signal.instrument}")
            return False
            
        # Проверка количества для BUY/SELL
        if signal.action in [TradingAction.BUY, TradingAction.SELL]:
            if not signal.quantity or signal.quantity <= 0:
                logger.warning("Некорректное количество")
                return False
                
            # Проверка размера позиции
            portfolio_value = portfolio.get("total_value", 0)
            position_value = signal.quantity * (signal.price or portfolio["market_data"][signal.instrument]["price"])
            
            if position_value > portfolio_value * self.max_position_size:
                logger.warning(f"Превышен максимальный размер позиции: {position_value}")
                return False
                
        return True
    
    def _get_recent_trades(self) -> List[Dict]:
        """Получение истории последних сделок"""
        return [
            cmd.execution_data for cmd in self.command_history[-10:] 
            if cmd.success and cmd.signal.action != TradingAction.HOLD
        ]
    
    def _get_hold_signal(self, reasoning: str) -> TradingSignal:
        """Создание HOLD сигнала"""
        return TradingSignal(
            action=TradingAction.HOLD,
            instrument="",
            confidence=1.0,
            reasoning=reasoning
        )
    
    def record_command_execution(self, signal: TradingSignal, success: bool, 
                               execution_data: Dict, error_message: Optional[str] = None):
        """Запись выполнения команды в историю"""
        import datetime
        
        command = ExecutedCommand(
            signal=signal,
            success=success,
            execution_data=execution_data,
            timestamp=datetime.datetime.now().isoformat(),
            error_message=error_message
        )
        
        self.command_history.append(command)
        
        # Сохраняем только последние 100 команд
        if len(self.command_history) > 100:
            self.command_history = self.command_history[-100:]
    
    def get_performance_metrics(self) -> Dict:
        """Метрики производительности AI"""
        if not self.command_history:
            return {}
            
        successful_trades = [cmd for cmd in self.command_history 
                           if cmd.success and cmd.signal.action != TradingAction.HOLD]
        total_trades = len(successful_trades)
        
        if total_trades == 0:
            return {"success_rate": 0, "total_trades": 0}
            
        success_rate = len([cmd for cmd in successful_trades if cmd.execution_data.get("profit", 0) > 0]) / total_trades
        
        return {
            "success_rate": success_rate,
            "total_trades": total_trades,
            "avg_confidence": sum(cmd.signal.confidence for cmd in successful_trades) / total_trades,
            "recent_commands": len(self.command_history)
        }