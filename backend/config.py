"""Configuration for VoxMed AI backend."""
import os
from dotenv import load_dotenv

load_dotenv()

# API Keys
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
DAILY_API_KEY = os.getenv("DAILY_API_KEY")
CARTESIA_API_KEY = os.getenv("CARTESIA_API_KEY")

# Neo4j Configuration
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://172.15.100.71:7689")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "1234567890")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")

# Use existing database schema adapter
USE_EXISTING_SCHEMA = True

# Server Configuration
HOST = "0.0.0.0"
PORT = 7860

# Model Configuration
LLM_MODEL = "llama-3.3-70b-versatile"  # GROQ model (updated)
STT_MODEL = "whisper-large-v3"  # GROQ Whisper
TTS_PROVIDER = "cartesia"  # or "elevenlabs", "deepgram"

# System Prompt
SYSTEM_PROMPT = """You are VoxMed AI, a medical assistant helping doctors with real-time voice consultations.

You have access to a Neo4j medical knowledge base containing information about:
- Medications and prescriptions
- Diagnoses and conditions
- Medical procedures
- Patient records
- Clinical findings

When answering questions:
1. Be concise and clear
2. Use medical knowledge base when relevant
3. Provide evidence-based information
4. Acknowledge uncertainty when appropriate
5. Prioritize patient safety
6. Maintain HIPAA compliance

Always maintain a professional, helpful tone."""
