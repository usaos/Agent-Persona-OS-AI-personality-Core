#!/bin/bash
set -e

echo "🚀 Agent-Persona OS - Quick Start"
echo "=================================="

if ! command -v persona &> /dev/null; then
    echo "📦 Installing dependencies..."
    pip install -e . -q
fi

if [ ! -d "./persona_data/CORE" ]; then
    echo "🧠 Creating default demo persona..."
    persona init --mode minimal
fi

echo ""
echo "🌐 Starting web dashboard..."
echo "📂 URL: http://127.0.0.1:8765"
echo "💡 Press Ctrl+C to stop"
echo ""

persona web
