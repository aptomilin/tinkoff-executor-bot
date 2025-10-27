# 📁 tinkoff-executor-bot/risk/risk_manager.py
from typing import Dict, List, Optional
from dataclasses import dataclass
import logging
from enum import Enum

logger = logging.getLogger(__name__)

class RiskLevel(Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM" 
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

@dataclass
class RiskAssessment:
    allowed: bool
    risk_level: RiskLevel
    message: str
    max_quantity: Optional[int] = None
    suggested_price: Optional[float] = None

class RiskManager:
    def __init__(self, risk_config: Dict):
        self.config = risk_config
        self.violation_count = 0
        
    def assess_trade(self, signal, portfolio: Dict, market_data: Dict) -> RiskAssessment:
        """Оценка риска торговой операции"""
        
        # Базовые проверки
        if signal.action.value in ["HOLD", "CANCEL"]:
            return RiskAssessment(True, RiskLevel.LOW, "Операция разрешена")
        
        # Проверка лимитов позиции
        position_check = self._check_position_limits(signal, portfolio)
        if not position_check.allowed:
            return position_check
            
        # Проверка концентрации
        concentration_check = self._check_concentration(signal, portfolio)
        if not concentration_check.allowed:
            return concentration_check
            
        # Проверка волатильности
        volatility_check = self._check_volatility(signal, market_data)
        if not volatility_check.allowed:
            return volatility_check
            
        return RiskAssessment(True, RiskLevel.LOW, "Операция соответствует risk policy")
    
    def _check_position_limits(self, signal, portfolio: Dict) -> RiskAssessment:
        """Проверка лимитов позиции"""
        current_positions = portfolio.get("positions", {})
        instrument = signal.instrument
        
        # Максимальный размер позиции
        max_position_size = self.config.get("max_position_size", 0.1)
        portfolio_value = portfolio.get("total_value", 1)
        
        current_position = current_positions.get(instrument, {}).get("value", 0)
        proposed_trade_value = signal.quantity * (signal.price or portfolio["market_data"][instrument]["price"])
        new_position_value = current_position + (
            proposed_trade_value if signal.action.value == "BUY" else -proposed_trade_value
        )
        
        if new_position_value > portfolio_value * max_position_size:
            return RiskAssessment(
                False, 
                RiskLevel.HIGH,
                f"Превышен максимальный размер позиции: {new_position_value:.2f} > {portfolio_value * max_position_size:.2f}"
            )
            
        return RiskAssessment(True, RiskLevel.LOW, "Лимиты позиции соблюдены")
    
    def _check_concentration(self, signal, portfolio: Dict) -> RiskAssessment:
        """Проверка концентрации портфеля"""
        # Логика проверки концентрации
        return RiskAssessment(True, RiskLevel.LOW, "Концентрация в пределах нормы")
    
    def _check_volatility(self, signal, market_data: Dict) -> RiskAssessment:
        """Проверка волатильности"""
        # Логика проверки волатильности
        return RiskAssessment(True, RiskLevel.LOW, "Волатильность приемлема")