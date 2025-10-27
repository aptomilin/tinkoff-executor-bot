import os
import requests
from typing import Tuple

class TelegramNotifier:
    def __init__(self):
        self.token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        self.chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
        self.enabled = os.getenv("TELEGRAM_ALERTS_ENABLED", "true").lower() == "true"
    
    def comprehensive_check(self) -> bool:
        """Полная проверка конфигурации Telegram"""
        print("🔍 ДИАГНОСТИКА TELEGRAM УВЕДОМЛЕНИЙ")
        print("=" * 50)
        
        # 1. Проверка включения уведомлений
        if not self.enabled:
            print("❌ Уведомления отключены (TELEGRAM_ALERTS_ENABLED=false)")
            return False
        
        # 2. Проверка наличия токена
        if not self.token:
            print("❌ Отсутствует TELEGRAM_BOT_TOKEN")
            return False
            
        # 3. Проверка наличия chat_id
        if not self.chat_id:
            print("❌ Отсутствует TELEGRAM_CHAT_ID")
            return False
        
        # 4. Проверка валидности токена
        if not self._verify_bot_token():
            return False
            
        # 5. Проверка доступности чата
        if not self._verify_chat_access():
            return False
            
        # 6. Тестовое сообщение
        if self._send_test_message():
            print("✅ Все проверки пройдены! Уведомления должны работать.")
            return True
            
        return False
    
    def _verify_bot_token(self) -> bool:
        """Проверка валидности токена бота"""
        url = f"https://api.telegram.org/bot{self.token}/getMe"
        try:
            response = requests.get(url, timeout=15)
            if response.status_code == 200:
                data = response.json()
                if data.get("ok"):
                    bot_name = data["result"]["username"]
                    print(f"✅ Бот @{bot_name} авторизован")
                    return True
                else:
                    print(f"❌ Неверный токен: {data.get('description', 'Unknown error')}")
                    return False
            else:
                print(f"❌ HTTP ошибка: {response.status_code}")
                return False
        except requests.exceptions.Timeout:
            print("❌ Таймаут подключения к Telegram API")
            return False
        except Exception as e:
            print(f"❌ Ошибка подключения: {e}")
            return False
    
    def _verify_chat_access(self) -> bool:
        """Проверка доступа к чату"""
        url = f"https://api.telegram.org/bot{self.token}/getChat"
        params = {"chat_id": self.chat_id}
        
        try:
            response = requests.get(url, params=params, timeout=15)
            if response.status_code == 200:
                data = response.json()
                if data.get("ok"):
                    chat_info = data["result"]
                    print(f"✅ Чат доступен: {chat_info.get('title', chat_info.get('username', 'N/A'))}")
                    return True
                else:
                    print(f"❌ Неверный chat_id: {data.get('description', 'Unknown error')}")
                    return False
            else:
                print(f"❌ Ошибка доступа к чату: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Ошибка проверки чата: {e}")
            return False
    
    def _send_test_message(self) -> bool:
        """Отправка тестового сообщения"""
        url = f"https://api.telegram.org/bot{self.token}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": "✅ Тестовое уведомление от Trading Bot\n\nЕсли вы видите это сообщение, уведомления работают корректно!",
            "parse_mode": "HTML"
        }
        
        try:
            response = requests.post(url, json=payload, timeout=15)
            if response.status_code == 200:
                print("✅ Тестовое сообщение отправлено!")
                return True
            else:
                error_msg = response.json().get('description', 'Unknown error')
                print(f"❌ Ошибка отправки: {error_msg}")
                return False
        except Exception as e:
            print(f"❌ Ошибка отправки сообщения: {e}")
            return False

# Запуск диагностики
if __name__ == "__main__":
    notifier = TelegramNotifier()
    notifier.comprehensive_check()
