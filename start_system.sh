#!/bin/bash

# Heritage Africa System Startup Script
echo "🚀 Starting Heritage Africa Content Intelligence System"
echo "=================================================="

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "❌ Virtual environment not found. Creating..."
    python -m venv .venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source .venv/bin/activate

# Install/update dependencies
echo "📦 Installing dependencies..."
pip install -q -r requirements.txt

# Check environment variables
echo "🔍 Checking environment..."
if [ ! -f ".env" ]; then
    echo "❌ .env file not found. Please create it with:"
    echo "ANTHROPIC_API_KEY=your-key-here"
    echo "SECRET_KEY=your-django-secret-key"
    echo "DEBUG=True"
    exit 1
fi

# Run migrations
echo "🗄️ Running database migrations..."
python manage.py makemigrations
python manage.py migrate

# Start the system
echo "✅ System ready!"
echo ""
echo "Choose an option:"
echo "1. Run integration tests"
echo "2. Start Django development server"
echo "3. Run interactive shell"
echo ""
read -p "Enter choice (1-3): " choice

case $choice in
    1)
        echo "🧪 Running full system integration tests..."
        python test_full_system_integration.py
        ;;
    2)
        echo "🌐 Starting Django development server..."
        echo "Access at: http://localhost:8000"
        python manage.py runserver
        ;;
    3)
        echo "🐍 Starting Django shell..."
        python manage.py shell
        ;;
    *)
        echo "❌ Invalid choice"
        exit 1
        ;;
esac
