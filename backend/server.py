"""VoxMed AI Backend Server - Simplified WebSocket Implementation."""
import asyncio
import logging
import os
import sys
import json
import base64
from aiohttp import web
import aiohttp

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.config import (
    HOST, PORT, 
    NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD, NEO4J_DATABASE,
    USE_EXISTING_SCHEMA, GROQ_API_KEY, SYSTEM_PROMPT, LLM_MODEL
)
from backend.neo4j_adapter import Neo4jMedicalAdapter
from backend.neo4j_mcp import Neo4jKnowledgeBase

# Try to import Groq for STT/LLM
try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False
    logging.warning("Groq not available. Install with: pip install groq")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global knowledge base instance
kb = None


async def init_kb():
    """Initialize Neo4j knowledge base connection."""
    global kb
    if USE_EXISTING_SCHEMA:
        kb = Neo4jMedicalAdapter(
            uri=NEO4J_URI,
            username=NEO4J_USERNAME,
            password=NEO4J_PASSWORD,
            database=NEO4J_DATABASE
        )
        logger.info("Neo4j knowledge base connected (using existing schema adapter)")
    else:
        kb = Neo4jKnowledgeBase(
            uri=NEO4J_URI,
            username=NEO4J_USERNAME,
            password=NEO4J_PASSWORD,
            database=NEO4J_DATABASE
        )
        logger.info("Neo4j knowledge base connected (using custom schema)")


async def cleanup_kb():
    """Cleanup Neo4j connection."""
    global kb
    if kb:
        kb.close()
        logger.info("Neo4j knowledge base disconnected")


async def health_check(request):
    """Health check endpoint."""
    return web.json_response({"status": "healthy", "service": "VoxMed AI"})


async def start_session(request):
    """
    Start a new voice session.
    Returns WebSocket connection info.
    """
    try:
        # For simplified implementation, just return success
        # WebSocket connection will be handled by /ws endpoint
        return web.json_response({
            "status": "ready",
            "ws_url": f"ws://{HOST}:{PORT}/ws",
            "message": "Connect to WebSocket endpoint"
        })
        
    except Exception as e:
        logger.error(f"Error starting session: {e}")
        return web.json_response({"error": str(e)}, status=500)


async def websocket_handler(request):
    """
    WebSocket handler for real-time voice interaction.
    Simplified implementation without full Pipecat pipeline.
    """
    ws = web.WebSocketResponse()
    await ws.prepare(request)
    
    logger.info("WebSocket connection established")
    
    # Initialize Groq client if available
    groq_client = None
    if GROQ_AVAILABLE and GROQ_API_KEY:
        groq_client = Groq(api_key=GROQ_API_KEY)
    
    conversation_history = []
    
    async def process_and_respond(ws, user_text, conversation_history, groq_client):
        """Process user text and generate response."""
        try:
            # Get medical context from Neo4j
            kb_context = kb.get_medical_context(user_text)
            
            # Build prompt
            messages = [{"role": "system", "content": SYSTEM_PROMPT}]
            messages.extend(conversation_history[-10:])  # Last 10 messages
            
            user_message = user_text
            if kb_context:
                user_message = f"{user_text}\n\nRelevant medical knowledge:\n{kb_context}"
            
            messages.append({"role": "user", "content": user_message})
            
            # Get LLM response
            if groq_client:
                response = groq_client.chat.completions.create(
                    model=LLM_MODEL,
                    messages=messages,
                    temperature=0.7,
                    max_tokens=500
                )
                
                assistant_message = response.choices[0].message.content
                
                # Update history
                conversation_history.append({"role": "user", "content": user_text})
                conversation_history.append({"role": "assistant", "content": assistant_message})
                
                # Send response
                await ws.send_json({
                    'type': 'response_text',
                    'data': {'text': assistant_message}
                })
            else:
                await ws.send_json({
                    'type': 'error',
                    'data': {'message': 'LLM not configured'}
                })
        except Exception as e:
            logger.error(f"Error processing request: {e}")
            await ws.send_json({
                'type': 'error',
                'data': {'message': str(e)}
            })
    
    try:
        async for msg in ws:
            if msg.type == aiohttp.WSMsgType.TEXT:
                try:
                    data = json.loads(msg.data)
                    msg_type = data.get('type')
                    
                    if msg_type == 'text':
                        # Handle text input (for testing)
                        user_text = data.get('text', '')
                        logger.info(f"Received text: {user_text}")
                        
                        # Process and respond
                        await process_and_respond(ws, user_text, conversation_history, groq_client)
                    
                    elif msg_type == 'audio_stt':
                        # Handle audio for Speech-to-Text
                        audio_base64 = data.get('audio', '')
                        audio_format = data.get('format', 'webm')
                        
                        logger.info(f"Received audio for STT: {len(audio_base64)} bytes")
                        
                        if groq_client and audio_base64:
                            try:
                                # Decode base64 audio
                                import base64
                                import tempfile
                                
                                audio_data = base64.b64decode(audio_base64)
                                
                                # Save to temporary file
                                with tempfile.NamedTemporaryFile(suffix=f'.{audio_format}', delete=False) as temp_audio:
                                    temp_audio.write(audio_data)
                                    temp_audio_path = temp_audio.name
                                
                                # Transcribe with Groq Whisper
                                with open(temp_audio_path, 'rb') as audio_file:
                                    transcription = groq_client.audio.transcriptions.create(
                                        file=audio_file,
                                        model="whisper-large-v3",
                                        response_format="text"
                                    )
                                
                                # Clean up temp file
                                import os
                                os.unlink(temp_audio_path)
                                
                                user_text = transcription.strip()
                                logger.info(f"Transcribed: {user_text}")
                                
                                # Send transcription back to client
                                await ws.send_json({
                                    'type': 'transcription',
                                    'data': {'text': user_text}
                                })
                                
                                # Process and respond
                                await process_and_respond(ws, user_text, conversation_history, groq_client)
                                
                            except Exception as e:
                                logger.error(f"STT error: {e}")
                                await ws.send_json({
                                    'type': 'error',
                                    'data': {'message': f'Speech recognition error: {str(e)}'}
                                })
                        else:
                            await ws.send_json({
                                'type': 'error',
                                'data': {'message': 'STT not configured or no audio data'}
                            })
                    
                    elif msg_type == 'clear_history':
                        logger.info("Clearing conversation history")
                        conversation_history.clear()
                        await ws.send_json({
                            'type': 'system',
                            'data': {'message': 'Conversation history cleared'}
                        })
                    
                    elif msg_type == 'audio':
                        # Handle audio input (placeholder)
                        await ws.send_json({
                            'type': 'transcription',
                            'data': {'text': 'Audio transcription: use audio_stt type instead'}
                        })
                    
                except json.JSONDecodeError:
                    logger.error("Invalid JSON received")
                    await ws.send_json({
                        'type': 'error',
                        'data': {'message': 'Invalid JSON'}
                    })
                except Exception as e:
                    logger.error(f"Error processing message: {e}")
                    await ws.send_json({
                        'type': 'error',
                        'data': {'message': str(e)}
                    })
            
            elif msg.type == aiohttp.WSMsgType.BINARY:
                # Handle binary audio data (placeholder)
                logger.info(f"Received audio data: {len(msg.data)} bytes")
                # In full implementation, this would go to STT
                await ws.send_json({
                    'type': 'transcription',
                    'data': {'text': 'Processing audio...'}
                })
            
            elif msg.type == aiohttp.WSMsgType.ERROR:
                logger.error(f"WebSocket error: {ws.exception()}")
    
    except Exception as e:
        logger.error(f"WebSocket handler error: {e}")
    
    finally:
        logger.info("WebSocket connection closed")
    
    return ws


async def query_kb(request):
    """
    Direct Neo4j knowledge base query endpoint.
    For testing and debugging.
    """
    try:
        data = await request.json()
        query_text = data.get("query", "")
        
        if not query_text:
            return web.json_response({"error": "Query text required"}, status=400)
        
        context = kb.get_medical_context(query_text)
        
        return web.json_response({
            "query": query_text,
            "context": context
        })
        
    except Exception as e:
        logger.error(f"Error querying KB: {e}")
        return web.json_response({"error": str(e)}, status=500)


async def init_app():
    """Initialize the web application."""
    app = web.Application()
    
    # Setup routes
    app.router.add_get("/health", health_check)
    app.router.add_post("/start-session", start_session)
    app.router.add_post("/query-kb", query_kb)
    app.router.add_get("/ws", websocket_handler)  # WebSocket endpoint
    
    # Enable CORS for frontend
    app.middlewares.append(cors_middleware)
    
    # Initialize KB on startup
    app.on_startup.append(lambda app: init_kb())
    app.on_cleanup.append(lambda app: cleanup_kb())
    
    return app


@web.middleware
async def cors_middleware(request, handler):
    """CORS middleware for cross-origin requests."""
    if request.method == "OPTIONS":
        response = web.Response()
    else:
        response = await handler(request)
    
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    
    return response


def main():
    """Main entry point."""
    logger.info(f"Starting VoxMed AI server on {HOST}:{PORT}")
    
    app = asyncio.run(init_app())
    web.run_app(app, host=HOST, port=PORT)


if __name__ == "__main__":
    main()
