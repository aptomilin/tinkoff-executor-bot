# 📁 tinkoff-executor-bot/ai/deepseek_gateway.py
import httpx
import json
import logging
from typing import Dict, List, Optional, AsyncGenerator
from dataclasses import dataclass
from enum import Enum
import asyncio
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

class TradingAction(Enum):
    BUY = "BUY"
    SELL = "SELL" 
    HOLD = "HOLD"
    CANCEL = "CANCEL"
    ANALYZE = "ANALYZE"

@dataclass
class TradingSignal:
    action: TradingAction
    instrument: str
    quantity: Optional[int] = None
    price: Optional[float] = None
    confidence: float = 0.0
    reasoning: str = ""
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    timeframe: str = "SHORT_TERM"  # SHORT_TERM, MEDIUM_TERM, LONG_TERM

@dataclass
class MarketContext:
    portfolio: Dict
    market_data: Dict
    risk_limits: Dict
    recent_trades: List

class DeepSeekTradingGateway:
    def __init__(self, api_key: str, base_url: str = "https://api.deepseek.com/v1"):
        self.api_key = api_key
        self.base_url = base_url
        self.client = httpx.AsyncClient(
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            timeout=30.0
        )
        
        # Системный промпт для торговли
        self.trading_prompt = """
Ты - профессиональный AI трейдер в управляющей компании. Твоя задача - анализировать рыночную ситуацию и принимать взвешенные торговые решения.

ПРАВИЛА:
1. Всегда учитывай текущий портфель и риск-профиль
2. Диверсифицируй риски
3. Следуй risk management правилам
4. Обосновывай каждое решение
5. Учитывай комиссии и ликвидность

ДОСТУПНЫЕ ДЕЙСТВИЯ:
- BUY: покупка инструмента
- SELL: продажа инструмента  
- HOLD: удержание позиции
- CANCEL: отмена ордера

ФОРМАТ ОТВЕТА:
{
    "action": "BUY|SELL|HOLD|CANCEL",
    "instrument": "тикер",
    "quantity": количество,
    "price": цена (опционально),
    "confidence": 0.95,
    "reasoning": "обоснование решения",
    "stop_loss": цена стоп-лосса,
    "take_profit": цена тейк-профита
}
"""

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def get_trading_signal(self, context: MarketContext) -> TradingSignal:
        """Получение торгового сигнала от DeepSeek AI"""
        try:
            prompt = self._build_trading_prompt(context)
            
            response = await self.client.post(
                f"{self.base_url}/chat/completions",
                json={
                    "model": "deepseek-chat",
                    "messages": [
                        {"role": "system", "content": self.trading_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.1,  # Низкая температура для консервативных решений
                    "max_tokens": 1000
                }
            )
            
            response.raise_for_status()
            data = response.json()
            
            return self._parse_ai_response(data, context)
            
        except Exception as e:
            logger.error(f"Ошибка получения сигнала от DeepSeek: {e}")
            # Возвращаем консервативный HOLD сигнал при ошибках
            return TradingSignal(
                action=TradingAction.HOLD,
                instrument="",
                confidence=0.0,
                reasoning=f"Ошибка AI: {str(e)}"
            )

    async def stream_analysis(self, context: MarketContext) -> AsyncGenerator[str, None]:
        """Стриминг анализа рынка от AI"""
        prompt = self._build_analysis_prompt(context)
        
        async with httpx.AsyncClient() as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                json={
                    "model": "deepseek-chat",
                    "messages": [
                        {"role": "system", "content": self.trading_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    "stream": True,
                    "temperature": 0.2
                },
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=60.0
            ) as response:
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data.strip() == "[DONE]":
                            break
                        try:
                            json_data = json.loads(data)
                            if "choices" in json_data and len(json_data["choices"]) > 0:
                                delta = json_data["choices"][0].get("delta", {})
                                if "content" in delta:
                                    yield delta["content"]
                        except json.JSONDecodeError:
                            continue

    def _build_trading_prompt(self, context: MarketContext) -> str:
        """Построение промпта для торговли"""
        return f"""
ТЕКУЩАЯ СИТУАЦИЯ:
- Портфель: {context.portfolio}
- Рыночные данные: {context.market_data}
- Риск-лимиты: {context.risk_limits}
- Последние сделки: {context.recent_trades[-5:] if context.recent_trades else 'Нет'}

ПРОАНАЛИЗИРУЙ СИТУАЦИЮ И ПРИМИ РЕШЕНИЕ:
1. Оцени риски и возможности
2. Проверь соответствие риск-лимитам
3. Предложи конкретное действие с обоснованием
"""

    def _build_analysis_prompt(self, context: MarketContext) -> str:
        """Построение промпта для анализа"""
        return f"""
ПРОВЕДИ ДЕТАЛЬНЫЙ АНАЛИЗ РЫНКА:

ДАННЫЕ:
- Состав портфеля: {context.portfolio}
- Текущие цены: {context.market_data}
- Риск-параметры: {context.risk_limits}

ЗАДАЧА:
1. Анализ текущих позиций
2. Выявление рыночных возможностей
3. Оценка рисков
4. Рекомендации по управлению
"""

    def _parse_ai_response(self, data: Dict, context: MarketContext) -> TradingSignal:
        """Парсинг ответа AI"""
        try:
            content = data["choices"][0]["message"]["content"]
            
            # Извлекаем JSON из ответа
            if "```json" in content:
                json_str = content.split("```json")[1].split("```")[0].strip()
            elif "{" in content:
                json_str = content[content.find("{"):content.rfind("}")+1]
            else:
                raise ValueError("JSON не найден в ответе AI")
            
            signal_data = json.loads(json_str)
            
            return TradingSignal(
                action=TradingAction(signal_data["action"]),
                instrument=signal_data["instrument"],
                quantity=signal_data.get("quantity"),
                price=signal_data.get("price"),
                confidence=signal_data.get("confidence", 0.0),
                reasoning=signal_data.get("reasoning", ""),
                stop_loss=signal_data.get("stop_loss"),
                take_profit=signal_data.get("take_profit")
            )
            
        except (KeyError, ValueError, json.JSONDecodeError) as e:
            logger.error(f"Ошибка парсинга ответа AI: {e}, content: {content}")
            return TradingSignal(
                action=TradingAction.HOLD,
                instrument="",
                confidence=0.0,
                reasoning=f"Ошибка парсинга: {str(e)}"
            )

    async def close(self):
        """Закрытие клиента"""
        await self.client.aclose()