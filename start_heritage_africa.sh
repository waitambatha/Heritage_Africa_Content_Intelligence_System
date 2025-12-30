#!/bin/bash

# Heritage Africa System Startup Script

echo "🚀 Starting Heritage Africa Content Intelligence System..."
echo "=================================================="

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "❌ Virtual environment not found. Please run:"
    echo "   python -m venv .venv"
    echo "   source .venv/bin/activate"
    echo "   pip install -r requirements.txt"
    exit 1
fi

# Activate virtual environment
echo "📦 Activating virtual environment..."
source .venv/bin/activate

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "❌ .env file not found. Please create it with your configuration."
    exit 1
fi

# Run migrations
echo "🗄️  Running database migrations..."
python manage.py migrate

# Start the server
echo "🌐 Starting Django development server..."
echo "📡 New endpoints available:"
echo "   - Travel Advisor: POST /api/travel_advisor/ask/"
echo "   - Full System:    POST /api/v1/complete/"
echo "   - API Docs:       GET /swagger/"
echo ""
echo "🧪 To test endpoints, run: python test_new_endpoints.py"
echo "=================================================="

python manage.py runserver
