# 📁 ai/real_deepseek_gateway.py
import os
import httpx
import json
import logging
from typing import Dict, Optional, AsyncGenerator
from dataclasses import dataclass
from enum import Enum
from tenacity import retry, stop_after_attempt, wait_exponential
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

class TradingAction(Enum):
    BUY = "BUY"
    SELL = "SELL" 
    HOLD = "HOLD"
    CANCEL = "CANCEL"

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

class RealDeepSeekGateway:
    def __init__(self, api_key: str, base_url: str = "https://api.deepseek.com/v1"):
        self.api_key = api_key
        self.base_url = base_url
        self.client = httpx.AsyncClient(
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            },
            timeout=30.0
        )
        
        # Системный промпт для торговли
        self.trading_prompt = """
Ты - профессиональный AI трейдер. Анализируй рыночную ситуацию и принимай торговые решения.

ДОСТУПНЫЕ ДЕЙСТВИЯ:
- BUY: покупка инструмента
- SELL: продажа инструмента  
- HOLD: удержание позиции
- CANCEL: отмена ордера

ФОРМАТ ОТВЕТА JSON:
{
    "action": "BUY|SELL|HOLD|CANCEL",
    "instrument": "тикер",
    "quantity": количество,
    "price": цена (для лимитных ордеров),
    "confidence": 0.95,
    "reasoning": "обоснование решения"
}
"""

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def get_trading_signal(self, market_data: Dict, portfolio: Dict) -> TradingSignal:
        """Получение торгового сигнала от DeepSeek AI"""
        
        # Если API ключ не настроен, используем заглушку
        if not self.api_key or self.api_key.startswith('your_'):
            logger.warning("DeepSeek API ключ не настроен, используется заглушка")
            return self._get_mock_signal(market_data, portfolio)
        
        try:
            prompt = self._build_trading_prompt(market_data, portfolio)
            
            response = await self.client.post(
                f"{self.base_url}/chat/completions",
                json={
                    "model": "deepseek-chat",
                    "messages": [
                        {"role": "system", "content": self.trading_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.1,
                    "max_tokens": 1000
                }
            )
            
            response.raise_for_status()
            data = response.json()
            
            return self._parse_ai_response(data)
            
        except Exception as e:
            logger.error(f"Ошибка получения сигнала от DeepSeek: {e}")
            # Возвращаем консервативный сигнал при ошибках
            return TradingSignal(
                action=TradingAction.HOLD,
                instrument="",
                confidence=0.0,
                reasoning=f"Ошибка AI: {str(e)}"
            )

    async def stream_market_analysis(self, market_data: Dict, portfolio: Dict) -> AsyncGenerator[str, None]:
        """Стриминг анализа рынка от AI"""
        
        if not self.api_key or self.api_key.startswith('your_'):
            yield "⚠️ DeepSeek API ключ не настроен. Используется демо-режим."
            return
        
        try:
            prompt = self._build_analysis_prompt(market_data, portfolio)
            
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
        except Exception as e:
            yield f"❌ Ошибка стриминга анализа: {str(e)}"

    def _build_trading_prompt(self, market_data: Dict, portfolio: Dict) -> str:
        """Построение промпта для торговли"""
        return f"""
ТЕКУЩАЯ СИТУАЦИЯ:
- Рыночные данные: {json.dumps(market_data, ensure_ascii=False)}
- Портфель: {json.dumps(portfolio, ensure_ascii=False)}

ПРОАНАЛИЗИРУЙ СИТУАЦИЮ И ПРИМИ РЕШЕНИЕ:
1. Оцени риски и возможности
2. Предложи конкретное действие с обоснованием
3. Укажи уверенность в решении (0.0-1.0)
"""

    def _build_analysis_prompt(self, market_data: Dict, portfolio: Dict) -> str:
        """Построение промпта для анализа"""
        return f"""
ПРОВЕДИ ДЕТАЛЬНЫЙ АНАЛИЗ РЫНКА:

ДАННЫЕ:
- Рыночные данные: {json.dumps(market_data, ensure_ascii=False)}
- Состав портфеля: {json.dumps(portfolio, ensure_ascii=False)}

ЗАДАЧА:
1. Анализ текущих позиций
2. Выявление рыночных возможностей  
3. Оценка рисков
4. Рекомендации по управлению
"""

    def _parse_ai_response(self, data: Dict) -> TradingSignal:
        """Парсинг ответа AI"""
        try:
            content = data["choices"][0]["message"]["content"]
            
            # Извлекаем JSON из ответа
            json_str = self._extract_json_from_response(content)
            signal_data = json.loads(json_str)
            
            return TradingSignal(
                action=TradingAction(signal_data["action"]),
                instrument=signal_data["instrument"],
                quantity=signal_data.get("quantity"),
                price=signal_data.get("price"),
                confidence=signal_data.get("confidence", 0.0),
                reasoning=signal_data.get("reasoning", "")
            )
            
        except (KeyError, ValueError, json.JSONDecodeError) as e:
            logger.error(f"Ошибка парсинга ответа AI: {e}")
            return TradingSignal(
                action=TradingAction.HOLD,
                instrument="",
                confidence=0.0,
                reasoning=f"Ошибка парсинга: {str(e)}"
            )

    def _extract_json_from_response(self, content: str) -> str:
        """Извлечение JSON из текстового ответа"""
        if "```json" in content:
            return content.split("```json")[1].split("```")[0].strip()
        elif "{" in content:
            return content[content.find("{"):content.rfind("}")+1]
        else:
            raise ValueError("JSON не найден в ответе AI")

    def _get_mock_signal(self, market_data: Dict, portfolio: Dict) -> TradingSignal:
        """Заглушка для тестирования когда API ключ не настроен"""
        # Простая логика для демонстрации
        if portfolio.get("cash", 0) > 10000:
            return TradingSignal(
                action=TradingAction.BUY,
                instrument="SBER",
                quantity=10,
                price=250.0,
                confidence=0.75,
                reasoning="Демо-режим: достаточно средств для покупки"
            )
        else:
            return TradingSignal(
                action=TradingAction.HOLD,
                instrument="",
                confidence=0.9,
                reasoning="Демо-режим: недостаточно средств или неопределенность"
            )

    async def close(self):
        """Закрытие клиента"""
        await self.client.aclose()

# Фабричная функция для создания gateway
def create_deepseek_gateway() -> RealDeepSeekGateway:
    """Создание экземпляра DeepSeek gateway с настройками из .env"""
    api_key = os.getenv("DEEPSEEK_API_KEY", "")
    return RealDeepSeekGateway(api_key=api_key)