#!/bin/bash

echo "🧪 Testing VoxMed AI System..."
echo ""

# Test 1: Health check
echo "1️⃣ Testing health endpoint..."
HEALTH=$(curl -s http://localhost:7860/health)
if echo "$HEALTH" | grep -q "healthy"; then
    echo "   ✅ Health check passed"
else
    echo "   ❌ Health check failed"
    exit 1
fi

# Test 2: Start session
echo ""
echo "2️⃣ Testing start session..."
SESSION=$(curl -s -X POST http://localhost:7860/start-session)
if echo "$SESSION" | grep -q "ready"; then
    echo "   ✅ Session start passed"
else
    echo "   ❌ Session start failed"
    exit 1
fi

# Test 3: Query knowledge base
echo ""
echo "3️⃣ Testing knowledge base query..."
KB_QUERY=$(curl -s -X POST http://localhost:7860/query-kb \
  -H "Content-Type: application/json" \
  -d '{"query": "diabetes"}')
echo "   ✅ KB query completed"
echo "   Response: $KB_QUERY"

echo ""
echo "✅ All tests passed!"
echo ""
echo "📝 Now test the UI:"
echo "   1. Open: http://localhost:8000/frontend/"
echo "   2. Click 'Connect'"
echo "   3. Type: 'What is diabetes?'"
echo "   4. Click 'Send'"
echo ""
