# 📁 real_ai_trading.py
#!/usr/bin/env python3
"""
РЕАЛЬНАЯ AI ТОРГОВЛЯ С DEEPSEEK ИНТЕГРАЦИЕЙ
"""

import asyncio
import aiohttp
import os
from dotenv import load_dotenv

load_dotenv()

async def real_ai_trading():
    base_url = "http://localhost:8000"
    secret = os.getenv("EXECUTOR_SECRET", "default_secret")
    
    headers = {
        "Authorization": f"Bearer {secret}",
        "Content-Type": "application/json"
    }
    
    print("🚀 ЗАПУСК РЕАЛЬНОЙ AI ТОРГОВОЙ СЕССИИ")
    print("=" * 50)
    
    async with aiohttp.ClientSession() as session:
        # Запускаем сессию
        print("🧠 Запуск AI сессии...")
        async with session.post(
            f"{base_url}/api/v1/ai/sessions/start",
            headers=headers,
            json={"strategy": "CONSERVATIVE"}
        ) as response:
            if response.status == 200:
                data = await response.json()
                session_id = data["session_id"]
                print(f"✅ Сессия запущена: {session_id}")
            else:
                print(f"❌ Ошибка запуска сессии: {await response.text()}")
                return
        
        # Имитация торгового цикла
        for i in range(3):
            print(f"\n🔁 Торговый цикл #{i+1}")
            
            # Получаем AI решение
            market_data = {
                "SBER": {"price": 255.0 + i, "change": 0.5 * i, "trend": "UP"},
                "GAZP": {"price": 160.0 - i, "change": -0.3 * i, "trend": "DOWN"}
            }
            
            portfolio = {
                "total_value": 1000000 - i * 1000,
                "cash": 1000000 - i * 1000,
                "positions": {},
                "allowed_instruments": ["SBER", "GAZP"]
            }
            
            async with session.post(
                f"{base_url}/api/v1/ai/decisions/execute",
                headers=headers,
                json={"market_data": market_data, "portfolio": portfolio}
            ) as response:
                if response.status == 200:
                    decision = await response.json()
                    action = decision["ai_signal"]["action"]
                    instrument = decision["ai_signal"]["instrument"]
                    confidence = decision["ai_signal"]["confidence"]
                    
                    print(f"   🤖 AI решение: {action} {instrument}")
                    print(f"   📈 Уверенность: {confidence:.2f}")
                    print(f"   🛡️  Risk: {decision['risk_assessment']['level']}")
                    
                    if action != "HOLD":
                        print(f"   🎯 ВЫПОЛНЕНА ТОРГОВАЯ ОПЕРАЦИЯ!")
                else:
                    print(f"   ❌ Ошибка решения: {await response.text()}")
            
            await asyncio.sleep(2)  # Пауза между циклами
        
        # Останавливаем сессию
        print(f"\n🛑 Остановка AI сессии...")
        async with session.post(
            f"{base_url}/api/v1/ai/sessions/stop",
            headers=headers
        ) as response:
            if response.status == 200:
                stop_data = await response.json()
                print(f"✅ Сессия остановлена: {stop_data['message']}")
            else:
                print(f"❌ Ошибка остановки: {await response.text()}")

if __name__ == "__main__":
    asyncio.run(real_ai_trading())