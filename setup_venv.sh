#!/bin/bash
echo "🚀 Настройка Virtual Environment для Tinkoff Executor Bot"
echo "=========================================================="

# Получаем абсолютный путь к директории скрипта
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

echo "📁 Рабочая директория: $SCRIPT_DIR"

# Проверка Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 не установлен"
    exit 1
fi

PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo "✅ Python3 обнаружен: $(python3 --version)"

# Удаляем старый venv если есть проблемы
if [ -d "venv" ]; then
    echo "🔄 Обнаружен существующий venv, пересоздаем..."
    rm -rf venv
fi

# Создание venv
echo "🔧 Создание virtual environment..."
python3 -m venv venv

if [ $? -ne 0 ]; then
    echo "❌ Не удалось создать virtual environment"
    exit 1
fi

echo "✅ Virtual environment создан в папке venv"

# Активация venv
echo "🔧 Активация venv..."
source venv/bin/activate

if [ $? -ne 0 ]; then
    echo "❌ Не удалось активировать venv"
    exit 1
fi

echo "✅ Venv активирован. Python: $(which python)"

# Проверяем пути
echo "🔍 Проверка путей:"
echo "   Python: $(which python)"
echo "   PIP: $(which pip)"

# Обновление pip с использованием полного пути
echo "🔄 Обновление pip..."
venv/bin/python -m pip install --upgrade pip

if [ $? -ne 0 ]; then
    echo "❌ Не удалось обновить pip"
    exit 1
fi

# Установка зависимостей с использованием полного пути
echo "📦 Установка зависимостей..."
if [ -f "requirements.txt" ]; then
    venv/bin/pip install -r requirements.txt
else
    echo "⚠️  requirements.txt не найден, устанавливаем базовые зависимости..."
    venv/bin/pip install fastapi uvicorn python-dotenv tinkoff-investments
fi

if [ $? -ne 0 ]; then
    echo "❌ Не удалось установить зависимости"
    exit 1
fi

echo "✅ Зависимости установлены"

# Создание скриптов с абсолютными путями
echo "📝 Создание скриптов управления..."

cat > start_app.sh << EOF
#!/bin/bash
# Автоматический запуск с проверкой venv

SCRIPT_DIR="\$( cd "\$( dirname "\${BASH_SOURCE[0]}" )" && pwd )"
cd "\$SCRIPT_DIR"

if [ -z "\$VIRTUAL_ENV" ]; then
    if [ -f "venv/bin/activate" ]; then
        echo "🔧 Активация virtual environment..."
        source venv/bin/activate
    else
        echo "❌ Virtual environment не найден!"
        echo "💡 Запустите: ./setup_venv.sh"
        exit 1
    fi
fi

echo "🚀 Запуск Tinkoff Executor Bot..."
echo "📁 Директория: \$SCRIPT_DIR"
echo "🐍 Python: \$(which python)"
python main.py
EOF

chmod +x start_app.sh

cat > check_security.sh << EOF
#!/bin/bash
# Проверка безопасности с автоматической активацией venv

SCRIPT_DIR="\$( cd "\$( dirname "\${BASH_SOURCE[0]}" )" && pwd )"
cd "\$SCRIPT_DIR"

if [ -z "\$VIRTUAL_ENV" ]; then
    if [ -f "venv/bin/activate" ]; then
        echo "🔧 Активация virtual environment..."
        source venv/bin/activate
    else
        echo "❌ Virtual environment не найден!"
        echo "💡 Запустите: ./setup_venv.sh"
        exit 1
    fi
fi

echo "🔍 Запуск проверки безопасности..."
echo "📁 Директория: \$SCRIPT_DIR"
echo "🐍 Python: \$(which python)"
python security_check.py
EOF

chmod +x check_security.sh

cat > update_dependencies.sh << EOF
#!/bin/bash
# Обновление зависимостей

SCRIPT_DIR="\$( cd "\$( dirname "\${BASH_SOURCE[0]}" )" && pwd )"
cd "\$SCRIPT_DIR"

if [ -z "\$VIRTUAL_ENV" ]; then
    if [ -f "venv/bin/activate" ]; then
        echo "🔧 Активация virtual environment..."
        source venv/bin/activate
    else
        echo "❌ Virtual environment не найден!"
        echo "💡 Запустите: ./setup_venv.sh"
        exit 1
    fi
fi

echo "📦 Обновление зависимостей..."
venv/bin/python -m pip install --upgrade pip
venv/bin/pip install --upgrade -r requirements.txt

echo "✅ Зависимости обновлены"
EOF

chmod +x update_dependencies.sh

# Проверка установки
echo "🔍 Проверка установки..."
venv/bin/python -c "import fastapi; print('✅ FastAPI установлен')"
venv/bin/python -c "import tinkoff.invest; print('✅ Tinkoff Invest установлен')"

echo ""
echo "🎉 НАСТРОЙКА ЗАВЕРШЕНА!"
echo "📋 ДЛЯ РАБОТЫ ИСПОЛЬЗУЙТЕ:"
echo "   ./start_app.sh          # Запуск приложения"
echo "   ./check_security.sh     # Проверка безопасности"
echo "   ./update_dependencies.sh # Обновление зависимостей"
echo ""
echo "💡 Venv будет активироваться автоматически!"
echo "📁 Текущая директория: $SCRIPT_DIR"