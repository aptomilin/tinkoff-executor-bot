#!/usr/bin/env python3
"""
Скрипт для настройки .env файла
"""

import os
import secrets

def setup_env():
    env_file = ".env"
    
    # Проверяем, существует ли .env файл
    if not os.path.exists(env_file):
        print("❌ .env файл не найден!")
        print("📝 Создайте .env файл из .env.example:")
        print("   cp .env.example .env")
        return False
    
    # Читаем текущий .env файл
    with open(env_file, 'r') as f:
        content = f.read()
    
    # Проверяем наличие EXECUTOR_SECRET
    if 'EXECUTOR_SECRET=' in content:
        print("✅ EXECUTOR_SECRET уже настроен")
        return True
    else:
        # Генерируем надежный секрет
        secret = secrets.token_urlsafe(64)
        
        # Добавляем EXECUTOR_SECRET в файл
        if content.strip() and not content.endswith('\n'):
            content += '\n'
        
        content += f"EXECUTOR_SECRET={secret}\n"
        
        # Записываем обратно
        with open(env_file, 'w') as f:
            f.write(content)
        
        print(f"✅ EXECUTOR_SECRET добавлен в .env файл")
        print(f"🔐 Сгенерированный секрет: {secret[:20]}...")
        return True

def check_env_completeness():
    """Проверка полноты .env файла"""
    required_vars = ['USE_SANDBOX', 'TINKOFF_TOKEN', 'EXECUTOR_SECRET']
    optional_vars = ['TELEGRAM_BOT_TOKEN', 'TELEGRAM_CHAT_ID']
    
    print("\n🔍 Проверка .env файла...")
    
    with open('.env', 'r') as f:
        env_content = f.read()
    
    all_ok = True
    
    for var in required_vars:
        if f"{var}=" in env_content:
            # Проверяем, что значение не пустое
            lines = env_content.split('\n')
            for line in lines:
                if line.startswith(f"{var}="):
                    value = line.split('=', 1)[1].strip()
                    if value and value not in ['', 'your_', 't.xxxx']:
                        print(f"✅ {var} - настроен")
                    else:
                        print(f"❌ {var} - значение пустое или шаблонное")
                        all_ok = False
                    break
        else:
            print(f"❌ {var} - отсутствует")
            all_ok = False
    
    for var in optional_vars:
        if f"{var}=" in env_content:
            print(f"✅ {var} - настроен (опционально)")
        else:
            print(f"⚠️  {var} - отсутствует (опционально)")
    
    return all_ok

if __name__ == "__main__":
    print("🛠️ Настройка .env файла...")
    
    if setup_env():
        if check_env_completeness():
            print("\n🎉 .env файл настроен корректно!")
            print("🚀 Теперь запустите: python test_complete_system.py")
        else:
            print("\n❌ .env файл требует дополнительной настройки")
            print("📝 Отредактируйте .env файл вручную:")
            print("   nano .env")
    else:
        print("\n❌ Не удалось настроить .env файл")