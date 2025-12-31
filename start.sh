#!/bin/bash

# VoxMed AI Startup Script

echo "🚀 Starting VoxMed AI..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install -q -r requirements.txt

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "⚠️  Warning: .env file not found!"
    echo "Please create .env file with required API keys."
    exit 1
fi

# Test Neo4j connection
echo "🔍 Testing Neo4j connection..."
python test_neo4j.py

if [ $? -ne 0 ]; then
    echo "⚠️  Neo4j connection test failed. Check your configuration."
    echo "Continuing anyway..."
fi

# Start backend server
echo "🎙️  Starting backend server..."
python backend/server.py &
BACKEND_PID=$!

# Wait for backend to start
sleep 3

# Start frontend server
echo "🌐 Starting frontend server..."
python -m http.server 8000 --directory . &
FRONTEND_PID=$!

echo ""
echo "✅ VoxMed AI is running!"
echo ""
echo "📍 Frontend: http://localhost:8000/frontend/"
echo "📍 Backend API: http://localhost:7860"
echo "📍 Health Check: http://localhost:7860/health"
echo ""
echo "Press Ctrl+C to stop all servers"

# Trap Ctrl+C and cleanup
trap "echo ''; echo '🛑 Stopping servers...'; kill $BACKEND_PID $FRONTEND_PID; exit" INT

# Wait for processes
wait
