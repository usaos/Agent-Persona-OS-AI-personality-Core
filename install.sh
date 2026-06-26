#!/bin/bash
set -e

echo "╔══════════════════════════════════════════════════════════════╗"
echo "║  Agent-Persona OS AI Personality Core - One-Click Install   ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found. Please install Python 3.10+"
    exit 1
fi

PY_VER=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "✅ Detected Python $PY_VER"
echo ""

echo "📦 Installing package and dependencies..."
pip install -e . -q

if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "📝 Created .env configuration file"
fi

echo ""
echo "🎉 Installation complete!"
echo ""
echo "🚀 Quick start:"
echo "   1. Run ./quickstart.sh  (zero-config demo, auto-open browser)"
echo "   2. Or run: persona init  (create your custom persona)"
echo "   3. Then run: persona web  (launch visual dashboard)"
echo ""
echo "💡 All data stored locally in ./persona_data, never uploaded"
