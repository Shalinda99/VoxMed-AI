"""Pipecat pipeline: STT → LLM → TTS."""
import logging
import os
from typing import AsyncGenerator
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.pipeline.task import PipelineTask, PipelineParams
from pipecat.frames.frames import (
    Frame,
    TextFrame,
    TranscriptionFrame,
    LLMMessagesFrame,
    EndFrame
)
from pipecat.processors.aggregators.llm_response import LLMResponseAggregator
from pipecat.services.groq import GroqLLMService, GroqSTTService
from pipecat.services.cartesia import CartesiaTTSService
from pipecat.transports.services.daily import DailyTransport, DailyParams

from config import GROQ_API_KEY, SYSTEM_PROMPT, LLM_MODEL
from neo4j_mcp import Neo4jKnowledgeBase

logger = logging.getLogger(__name__)


class MedicalPipelineProcessor:
    """
    Custom processor that integrates Neo4j knowledge base
    into the LLM pipeline.
    """
    
    def __init__(self, kb: Neo4jKnowledgeBase):
        self.kb = kb
        self.conversation_history = []
    
    async def process_frame(self, frame: Frame) -> AsyncGenerator[Frame, None]:
        """Process frames and augment with KB context."""
        
        # Handle transcription frames (STT output)
        if isinstance(frame, TranscriptionFrame):
            user_text = frame.text
            logger.info(f"User said: {user_text}")
            
            # Get medical context from Neo4j
            kb_context = self.kb.get_medical_context(user_text)
            
            # Build messages for LLM
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT}
            ]
            
            # Add conversation history
            messages.extend(self.conversation_history)
            
            # Add current user message with KB context
            user_message = user_text
            if kb_context:
                user_message = f"{user_text}\n\nRelevant medical knowledge:\n{kb_context}"
            
            messages.append({"role": "user", "content": user_message})
            
            # Update history
            self.conversation_history.append({"role": "user", "content": user_text})
            
            # Create LLM messages frame
            yield LLMMessagesFrame(messages)
        
        # Handle text frames (LLM output)
        elif isinstance(frame, TextFrame):
            # Store assistant response in history
            self.conversation_history.append({"role": "assistant", "content": frame.text})
            
            # Keep history manageable (last 10 messages)
            if len(self.conversation_history) > 10:
                self.conversation_history = self.conversation_history[-10:]
            
            yield frame
        
        else:
            yield frame


async def create_pipeline(kb: Neo4jKnowledgeBase, transport: DailyTransport):
    """
    Create the main Pipecat pipeline: STT → LLM → TTS.
    
    Pipeline flow:
    1. Audio input → STT (Groq Whisper)
    2. Transcription → Medical Processor (adds Neo4j context)
    3. Augmented query → LLM (Groq)
    4. LLM response → TTS (Cartesia)
    5. Audio output → User
    """
    
    # Initialize services
    stt_service = GroqSTTService(
        api_key=GROQ_API_KEY,
        model="whisper-large-v3"
    )
    
    llm_service = GroqLLMService(
        api_key=GROQ_API_KEY,
        model=LLM_MODEL
    )
    
    tts_service = CartesiaTTSService(
        api_key=os.getenv("CARTESIA_API_KEY"),  # Add to .env if using Cartesia
        voice_id="a0e99841-438c-4a64-b679-ae501e7d6091"  # Default voice
    )
    
    # Create medical processor
    medical_processor = MedicalPipelineProcessor(kb)
    
    # Build pipeline
    pipeline = Pipeline([
        transport.input(),           # Audio input from client
        stt_service,                 # Speech-to-text
        medical_processor,           # Add medical context
        llm_service,                 # LLM processing
        LLMResponseAggregator(),     # Aggregate streaming tokens
        tts_service,                 # Text-to-speech
        transport.output()           # Audio output to client
    ])
    
    return pipeline


async def run_pipeline(room_url: str, token: str, kb: Neo4jKnowledgeBase):
    """Run the Pipecat pipeline with Daily transport."""
    
    # Configure Daily transport for WebRTC
    transport = DailyTransport(
        room_url,
        token,
        "VoxMed AI Bot",
        DailyParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            transcription_enabled=True,
            vad_enabled=True  # Voice activity detection
        )
    )
    
    # Create pipeline
    pipeline = await create_pipeline(kb, transport)
    
    # Create and run task
    task = PipelineTask(pipeline, PipelineParams(allow_interruptions=True))
    
    # Run the pipeline
    runner = PipelineRunner()
    await runner.run(task)
