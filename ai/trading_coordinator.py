# 📁 tinkoff-executor-bot/ai/trading_coordinator.py
import asyncio
import logging
from typing import Dict, Optional
from dataclasses import dataclass
from datetime import datetime
import json

from .deepseek_gateway import DeepSeekTradingGateway, TradingSignal
from .command_interpreter import AICommandInterpreter
from risk.risk_manager import RiskManager
from handlers.trade_executor import TradeExecutor
from monitoring.metrics import ai_trading_metrics

logger = logging.getLogger(__name__)

@dataclass
class TradingSession:
    session_id: str
    start_time: datetime
    status: str
    metrics: Dict

class AITradingCoordinator:
    def __init__(self, deepseek_api_key: str, trading_executor: TradeExecutor, 
                 risk_config: Dict):
        self.gateway = DeepSeekTradingGateway(deepseek_api_key)
        self.interpreter = AICommandInterpreter(self.gateway)
        self.risk_manager = RiskManager(risk_config)
        self.executor = trading_executor
        self.active_session: Optional[TradingSession] = None
        
    async def start_trading_session(self, initial_portfolio: Dict, 
                                  strategy: str = "CONSERVATIVE") -> str:
        """Запуск торговой сессии AI"""
        session_id = f"ai_session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        self.active_session = TradingSession(
            session_id=session_id,
            start_time=datetime.now(),
            status="ACTIVE",
            metrics={}
        )
        
        logger.info(f"🚀 Запущена AI торговая сессия: {session_id}")
        
        # Запуск фоновой задачи для мониторинга
        asyncio.create_task(self._monitoring_loop())
        
        return session_id
    
    async def execute_ai_decision(self, market_data: Dict, portfolio: Dict) -> Dict:
        """Выполнение решения AI на основе текущей ситуации"""
        if not self.active_session:
            return {"error": "Нет активной торговой сессии"}
        
        try:
            # Получаем сигнал от AI
            signal = await self.interpreter.process_market_situation(
                portfolio, market_data, self.risk_manager.config
            )
            
            # Оценка рисков
            risk_assessment = self.risk_manager.assess_trade(signal, portfolio, market_data)
            
            if not risk_assessment.allowed:
                logger.warning(f"Операция отклонена Risk Manager: {risk_assessment.message}")
                self.interpreter.record_command_execution(
                    signal, False, {}, risk_assessment.message
                )
                return {
                    "action": "REJECTED",
                    "reason": risk_assessment.message,
                    "risk_level": risk_assessment.risk_level.value
                }
            
            # Исполнение торговой операции
            if signal.action.value in ["BUY", "SELL"]:
                execution_result = await self._execute_trade(signal, portfolio)
            elif signal.action.value == "CANCEL":
                execution_result = await self._execute_cancel(signal)
            else:  # HOLD
                execution_result = {"status": "HOLD", "message": signal.reasoning}
            
            # Запись в историю
            self.interpreter.record_command_execution(
                signal, 
                execution_result.get("status") == "EXECUTED",
                execution_result
            )
            
            # Обновление метрик
            ai_trading_metrics.labels(
                action=signal.action.value,
                instrument=signal.instrument,
                success=execution_result.get("status") == "EXECUTED"
            ).inc()
            
            return {
                "session_id": self.active_session.session_id,
                "ai_signal": {
                    "action": signal.action.value,
                    "instrument": signal.instrument,
                    "quantity": signal.quantity,
                    "confidence": signal.confidence,
                    "reasoning": signal.reasoning
                },
                "risk_assessment": {
                    "level": risk_assessment.risk_level.value,
                    "message": risk_assessment.message
                },
                "execution_result": execution_result,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Ошибка в AI торговой сессии: {e}")
            return {"error": str(e)}
    
    async def _execute_trade(self, signal: TradingSignal, portfolio: Dict) -> Dict:
        """Исполнение торговой операции"""
        try:
            # Преобразование сигнала в команду
            command = {
                "command_id": f"ai_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "instrument": signal.instrument,
                "operation": signal.action.value,
                "order_type": "LIMIT" if signal.price else "MARKET",
                "quantity": signal.quantity,
                "price": signal.price
            }
            
            # Исполнение через торговый исполнитель
            result = await self.executor.place_order(**command)
            
            # Дополнительные ордера для SL/TP
            if signal.stop_loss or signal.take_profit:
                await self._manage_risk_orders(signal, result.get("order_id"))
            
            return result
            
        except Exception as e:
            logger.error(f"Ошибка исполнения торговой операции: {e}")
            return {"status": "ERROR", "message": str(e)}
    
    async def _manage_risk_orders(self, signal: TradingSignal, main_order_id: str):
        """Управление стоп-ордерами"""
        # Логика для установки SL/TP ордеров
        pass
    
    async def _execute_cancel(self, signal: TradingSignal) -> Dict:
        """Исполнение команды отмены"""
        # Логика отмены ордеров
        return {"status": "CANCELLED", "message": "Cancel command executed"}
    
    async def _monitoring_loop(self):
        """Фоновый мониторинг торговой сессии"""
        while self.active_session and self.active_session.status == "ACTIVE":
            try:
                # Обновление метрик сессии
                metrics = self.interpreter.get_performance_metrics()
                self.active_session.metrics.update(metrics)
                
                # Логирование состояния
                logger.info(f"AI Session Metrics: {metrics}")
                
                await asyncio.sleep(60)  # Каждую минуту
                
            except Exception as e:
                logger.error(f"Ошибка в мониторинге: {e}")
                await asyncio.sleep(30)
    
    async def stop_trading_session(self) -> Dict:
        """Остановка торговой сессии"""
        if not self.active_session:
            return {"error": "Нет активной сессии"}
        
        self.active_session.status = "STOPPED"
        
        session_report = {
            "session_id": self.active_session.session_id,
            "duration": str(datetime.now() - self.active_session.start_time),
            "final_metrics": self.active_session.metrics,
            "total_commands": len(self.interpreter.command_history)
        }
        
        logger.info(f"🛑 Остановлена AI торговая сессия: {session_report}")
        
        self.active_session = None
        return session_report
    
    async def get_session_analysis(self) -> Dict:
        """Получение анализа торговой сессии"""
        if not self.active_session:
            return {"error": "Нет активной сессии"}
        
        context = MarketContext(
            portfolio={},  # Нужно получить актуальные данные
            market_data={},
            risk_limits=self.risk_manager.config,
            recent_trades=self.interpreter._get_recent_trades()
        )
        
        analysis = ""
        async for chunk in self.gateway.stream_analysis(context):
            analysis += chunk
        
        return {
            "session_id": self.active_session.session_id,
            "ai_analysis": analysis,
            "performance_metrics": self.active_session.metrics
        }