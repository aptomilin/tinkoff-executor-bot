# 📁 security/input_validation.py
"""
МОДУЛЬ ВАЛИДАЦИИ ВХОДНЫХ ДАННЫХ ДЛЯ БЕЗОПАСНОСТИ
"""

import re
from typing import Any, Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class InputValidator:
    """Класс для валидации входных данных"""
    
    @staticmethod
    def validate_figi(figi: str) -> bool:
        """Валидация FIGI кода"""
        if not figi or not isinstance(figi, str):
            return False
        
        # FIGI обычно 12 символов, буквы и цифры
        if len(figi) != 12:
            return False
        
        if not re.match(r'^[A-Z0-9]+$', figi):
            return False
            
        return True
    
    @staticmethod
    def validate_ticker(ticker: str) -> bool:
        """Валидация тикера"""
        if not ticker or not isinstance(ticker, str):
            return False
        
        # Тикер обычно 1-10 символов, буквы и цифры
        if len(ticker) > 10:
            return False
        
        if not re.match(r'^[A-Z0-9]+$', ticker):
            return False
            
        return True
    
    @staticmethod
    def validate_quantity(quantity: int) -> bool:
        """Валидация количества"""
        if not isinstance(quantity, int):
            return False
        
        if quantity <= 0 or quantity > 1000000:  # Разумные лимиты
            return False
            
        return True
    
    @staticmethod
    def validate_price(price: float) -> bool:
        """Валидация цены"""
        if not isinstance(price, (int, float)):
            return False
        
        if price <= 0 or price > 10**9:  # Разумные лимиты
            return False
            
        return True
    
    @staticmethod
    def validate_order_params(order_data: Dict[str, Any]) -> Dict[str, Any]:
        """Комплексная валидация параметров ордера"""
        errors = []
        
        # Проверка обязательных полей
        required_fields = ['figi', 'operation', 'quantity']
        for field in required_fields:
            if field not in order_data:
                errors.append(f"Missing required field: {field}")
        
        # Валидация FIGI
        if 'figi' in order_data and not InputValidator.validate_figi(order_data['figi']):
            errors.append("Invalid FIGI format")
        
        # Валидация операции
        if 'operation' in order_data and order_data['operation'].upper() not in ['BUY', 'SELL']:
            errors.append("Operation must be BUY or SELL")
        
        # Валидация количества
        if 'quantity' in order_data and not InputValidator.validate_quantity(order_data['quantity']):
            errors.append("Invalid quantity")
        
        # Валидация цены для лимитных ордеров
        if order_data.get('order_type') == 'limit' and 'price' in order_data:
            if not InputValidator.validate_price(order_data['price']):
                errors.append("Invalid price for limit order")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors
        }
    
    @staticmethod
    def sanitize_string(value: str) -> str:
        """Санитизация строковых значений"""
        if not isinstance(value, str):
            return ""
        
        # Удаляем потенциально опасные символы
        sanitized = re.sub(r'[<>"\']', '', value.strip())
        return sanitized[:1000]  # Ограничение длины