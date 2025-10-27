# 📁 tinkoff-executor-bot/web/ai_api.py
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel
from typing import Dict, Optional
import logging

from ai.trading_coordinator import AITradingCoordinator
from config.settings import settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/ai", tags=["AI Trading"])

# Модели запросов
class StartSessionRequest(BaseModel):
    strategy: str = "CONSERVATIVE"
    initial_capital: Optional[float] = None

class TradingDecisionRequest(BaseModel):
    market_data: Dict
    portfolio: Dict

class SessionAnalysisResponse(BaseModel):
    session_id: str
    ai_analysis: str
    performance_metrics: Dict

# Глобальный координатор
_ai_coordinator: Optional[AITradingCoordinator] = None

def get_ai_coordinator():
    """Dependency для получения AI координатора"""
    global _ai_coordinator
    if _ai_coordinator is None:
        from handlers.trade_executor import get_executor
        executor = get_executor()
        
        risk_config = {
            "max_position_size": 0.1,
            "max_daily_loss": 0.05,
            "allowed_instruments": ["SBER", "GAZP", "YNDX", "VTBR"]
        }
        
        _ai_coordinator = AITradingCoordinator(
            deepseek_api_key=settings.DEEPSEEK_API_KEY,
            trading_executor=executor,
            risk_config=risk_config
        )
    return _ai_coordinator

@router.post("/sessions/start")
async def start_ai_session(request: StartSessionRequest, 
                          coordinator: AITradingCoordinator = Depends(get_ai_coordinator)):
    """Запуск AI торговой сессии"""
    try:
        # Здесь должна быть логика получения портфеля
        portfolio = await get_current_portfolio()
        
        session_id = await coordinator.start_trading_session(
            initial_portfolio=portfolio,
            strategy=request.strategy
        )
        
        return {
            "session_id": session_id,
            "status": "STARTED",
            "strategy": request.strategy
        }
        
    except Exception as e:
        logger.error(f"Ошибка запуска AI сессии: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/decisions/execute")
async def execute_ai_decision(request: TradingDecisionRequest,
                             coordinator: AITradingCoordinator = Depends(get_ai_coordinator)):
    """Выполнение решения AI на основе текущей рыночной ситуации"""
    try:
        result = await coordinator.execute_ai_decision(
            market_data=request.market_data,
            portfolio=request.portfolio
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Ошибка выполнения AI решения: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/sessions/{session_id}/analysis")
async def get_session_analysis(session_id: str,
                              coordinator: AITradingCoordinator = Depends(get_ai_coordinator)):
    """Получение анализа торговой сессии от AI"""
    try:
        analysis = await coordinator.get_session_analysis()
        return analysis
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/sessions/stop")
async def stop_ai_session(coordinator: AITradingCoordinator = Depends(get_ai_coordinator)):
    """Остановка активной AI сессии"""
    try:
        report = await coordinator.stop_trading_session()
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/performance")
async def get_ai_performance(coordinator: AITradingCoordinator = Depends(get_ai_coordinator)):
    """Получение метрик производительности AI"""
    try:
        metrics = coordinator.interpreter.get_performance_metrics()
        return metrics
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

async def get_current_portfolio() -> Dict:
    """Получение текущего состояния портфеля"""
    # Заглушка - должна быть реализована логика получения портфеля
    return {
        "total_value": 1000000,
        "positions": {},
        "cash": 1000000,
        "allowed_instruments": ["SBER", "GAZP", "YNDX", "VTBR"]
    }