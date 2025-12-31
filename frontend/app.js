/**
 * VoxMed AI Frontend - Real-Time Voice Interaction
 * Pure JavaScript implementation with WebRTC/WebSockets
 */

class VoxMedClient {
    constructor() {
        this.serverUrl = 'http://localhost:7860';
        this.connected = false;
        this.mediaStream = null;
        this.audioContext = null;
        this.analyser = null;
        this.websocket = null;
        this.isRecording = false;
        
        // UI Elements
        this.statusIndicator = document.getElementById('statusIndicator');
        this.statusText = document.getElementById('statusText');
        this.connectBtn = document.getElementById('connectBtn');
        this.micBtn = document.getElementById('micBtn');
        this.volumeBar = document.getElementById('volumeBar');
        this.transcriptBox = document.getElementById('transcriptBox');
        this.responseBox = document.getElementById('responseBox');
        this.historyBox = document.getElementById('historyBox');
        this.audioPlayer = document.getElementById('audioPlayer');
        this.textInput = document.getElementById('textInput');
        this.sendBtn = document.getElementById('sendBtn');
        this.ttsToggleBtn = document.getElementById('ttsToggle');
        this.clearBtn = document.getElementById('clearBtn');
        
        // Conversation state
        this.conversationHistory = [];
        
        // Text-to-Speech setup
        this.ttsEnabled = true;
        this.speechSynthesis = window.speechSynthesis;
        this.ttsVoice = null;
        
        this.initializeTTS();
        
        this.initializeEventListeners();
    }
    
    initializeTTS() {
        // Initialize Text-to-Speech
        if ('speechSynthesis' in window) {
            console.log('✅ Text-to-Speech available');
            
            // Load voices
            const loadVoices = () => {
                const voices = this.speechSynthesis.getVoices();
                // Prefer English voices
                this.ttsVoice = voices.find(v => v.lang.startsWith('en')) || voices[0];
                console.log('Selected voice:', this.ttsVoice?.name);
            };
            
            // Voices may load asynchronously
            if (this.speechSynthesis.getVoices().length > 0) {
                loadVoices();
            } else {
                this.speechSynthesis.addEventListener('voiceschanged', loadVoices);
            }
        } else {
            console.warn('⚠️ Text-to-Speech not supported in this browser');
            this.ttsEnabled = false;
        }
    }
    
    speak(text) {
        if (!this.ttsEnabled || !text) return;
        
        // Cancel any ongoing speech
        this.speechSynthesis.cancel();
        
        // Create utterance
        const utterance = new SpeechSynthesisUtterance(text);
        
        // Configure voice
        if (this.ttsVoice) {
            utterance.voice = this.ttsVoice;
        }
        
        // Configure speech parameters
        utterance.rate = 1.0;  // Speed (0.1 to 10)
        utterance.pitch = 1.0; // Pitch (0 to 2)
        utterance.volume = 1.0; // Volume (0 to 1)
        
        // Event handlers
        utterance.onstart = () => {
            console.log('🔊 Speaking:', text.substring(0, 50) + '...');
        };
        
        utterance.onend = () => {
            console.log('✅ Speech finished');
        };
        
        utterance.onerror = (event) => {
            console.error('❌ Speech error:', event.error);
        };
        
        // Speak
        this.speechSynthesis.speak(utterance);
    }
    
    stopSpeaking() {
        if (this.speechSynthesis) {
            this.speechSynthesis.cancel();
        }
    }
    
    initializeEventListeners() {
        this.connectBtn.addEventListener('click', () => this.toggleConnection());
        this.micBtn.addEventListener('click', () => this.toggleMicrophone());
        this.sendBtn.addEventListener('click', () => this.sendTextMessage());
        this.ttsToggleBtn.addEventListener('click', () => this.toggleTTS());
        this.clearBtn.addEventListener('click', () => this.clearConversation());
        this.textInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.sendTextMessage();
            }
        });
    }
    
    toggleTTS() {
        this.ttsEnabled = !this.ttsEnabled;
        
        if (this.ttsEnabled) {
            this.ttsToggleBtn.textContent = '🔊 Voice ON';
            this.ttsToggleBtn.classList.remove('btn-muted');
            this.addToHistory('system', 'Voice output enabled');
        } else {
            this.ttsToggleBtn.textContent = '🔇 Voice OFF';
            this.ttsToggleBtn.classList.add('btn-muted');
            this.stopSpeaking();
            this.addToHistory('system', 'Voice output disabled');
        }
    }
    
    clearConversation() {
        if (!confirm('Are you sure you want to clear the conversation history?')) return;
        
        // Clear local state
        this.conversationHistory = [];
        
        // Clear UI
        this.transcriptBox.innerHTML = '<p class="placeholder">Your speech will appear here...</p>';
        this.responseBox.innerHTML = '<p class="placeholder">AI responses will appear here...</p>';
        this.historyBox.innerHTML = '<p class="placeholder">Conversation history will appear here...</p>';
        
        // Notify backend
        if (this.websocket && this.websocket.readyState === WebSocket.OPEN) {
            this.websocket.send(JSON.stringify({
                type: 'clear_history'
            }));
        }
        
        console.log('Conversation cleared');
        this.stopSpeaking();
    }
    
    sendTextMessage() {
        const text = this.textInput.value.trim();
        if (!text || !this.connected || !this.websocket) return;
        
        console.log('Sending text message:', text);
        
        // Send to backend
        this.websocket.send(JSON.stringify({
            type: 'text',
            text: text
        }));
        
        // Update UI
        this.updateTranscript(text);
        this.addToHistory('user', text);
        this.textInput.value = '';
        this.updateResponse('Processing...');
    }
    
    async toggleConnection() {
        if (this.connected) {
            this.disconnect();
        } else {
            await this.connect();
        }
    }
    
    async connect() {
        try {
            this.updateStatus('Connecting...', false);
            
            // Request microphone access
            this.mediaStream = await navigator.mediaDevices.getUserMedia({ 
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true
                } 
            });
            
            // Setup audio context for visualization
            this.setupAudioVisualization();
            
            // Start session with backend
            const response = await fetch(`${this.serverUrl}/start-session`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });
            
            if (!response.ok) {
                throw new Error('Failed to start session');
            }
            
            const data = await response.json();
            
            // Connect to Daily room (or WebSocket depending on implementation)
            await this.connectToRoom(data.room_url, data.token);
            
            this.connected = true;
            this.updateStatus('Connected', true);
            this.connectBtn.textContent = 'Disconnect';
            this.micBtn.disabled = false;
            this.sendBtn.disabled = false;
            this.textInput.disabled = false;
            
            this.addToHistory('system', 'Connected to VoxMed AI. You can start speaking or type your question.');
            
        } catch (error) {
            console.error('Connection error:', error);
            this.updateStatus('Connection failed', false);
            alert('Failed to connect: ' + error.message);
        }
    }
    
    disconnect() {
        // Stop any ongoing speech
        this.stopSpeaking();
        
        if (this.mediaStream) {
            this.mediaStream.getTracks().forEach(track => track.stop());
            this.mediaStream = null;
        }
        
        if (this.audioContext) {
            this.audioContext.close();
            this.audioContext = null;
        }
        
        if (this.websocket) {
            this.websocket.close();
            this.websocket = null;
        }
        
        this.connected = false;
        this.isRecording = false;
        this.updateStatus('Disconnected', false);
        this.connectBtn.textContent = 'Connect';
        this.micBtn.disabled = true;
        this.micBtn.classList.remove('active');
        this.sendBtn.disabled = true;
        this.textInput.disabled = true;
        
        this.addToHistory('system', 'Disconnected from VoxMed AI.');
    }
    
    setupAudioVisualization() {
        this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
        this.analyser = this.audioContext.createAnalyser();
        const source = this.audioContext.createMediaStreamSource(this.mediaStream);
        source.connect(this.analyser);
        
        this.analyser.fftSize = 256;
        const bufferLength = this.analyser.frequencyBinCount;
        const dataArray = new Uint8Array(bufferLength);
        
        const updateVolume = () => {
            if (!this.isRecording) {
                this.volumeBar.style.width = '0%';
                return;
            }
            
            this.analyser.getByteFrequencyData(dataArray);
            const average = dataArray.reduce((a, b) => a + b) / bufferLength;
            const percentage = (average / 255) * 100;
            this.volumeBar.style.width = percentage + '%';
            
            requestAnimationFrame(updateVolume);
        };
        
        updateVolume();
    }
    
    async connectToRoom(roomUrl, token) {
        // Connect to WebSocket
        const wsUrl = this.serverUrl.replace('http', 'ws') + '/ws';
        console.log('Connecting to WebSocket:', wsUrl);
        
        this.websocket = new WebSocket(wsUrl);
        
        this.websocket.onopen = () => {
            console.log('WebSocket connected successfully');
            this.addToHistory('system', 'WebSocket connected. Ready to process voice.');
        };
        
        this.websocket.onmessage = (event) => {
            try {
                const message = JSON.parse(event.data);
                console.log('Received message:', message);
                this.handleMessage(message);
            } catch (error) {
                console.error('Error parsing message:', error);
            }
        };
        
        this.websocket.onerror = (error) => {
            console.error('WebSocket error:', error);
            this.addToHistory('system', 'WebSocket error occurred');
        };
        
        this.websocket.onclose = () => {
            console.log('WebSocket closed');
            if (this.connected) {
                this.addToHistory('system', 'Connection lost. Please reconnect.');
                this.disconnect();
            }
        };
        
        // Wait for connection to be established
        return new Promise((resolve, reject) => {
            const timeout = setTimeout(() => {
                reject(new Error('WebSocket connection timeout'));
            }, 5000);
            
            this.websocket.addEventListener('open', () => {
                clearTimeout(timeout);
                resolve();
            }, { once: true });
            
            this.websocket.addEventListener('error', () => {
                clearTimeout(timeout);
                reject(new Error('WebSocket connection failed'));
            }, { once: true });
        });
    }
    
    toggleMicrophone() {
        if (this.isRecording) {
            this.stopRecording();
        } else {
            this.startRecording();
        }
    }
    
    startRecording() {
        if (!this.connected || !this.mediaStream) return;
        
        this.isRecording = true;
        this.micBtn.classList.add('active');
        this.micBtn.querySelector('span:last-child').textContent = 'Stop Speaking';
        
        // Start sending audio data
        this.startAudioStreaming();
        
        this.updateTranscript('Listening...');
    }
    
    stopRecording() {
        this.isRecording = false;
        this.micBtn.classList.remove('active');
        this.micBtn.querySelector('span:last-child').textContent = 'Start Speaking';
        
        // Stop sending audio data
        this.stopAudioStreaming();
    }
    
    startAudioStreaming() {
        // Real-time audio streaming with STT
        console.log('Starting real-time audio streaming...');
        
        try {
            const options = { mimeType: 'audio/webm;codecs=opus' };
            this.mediaRecorder = new MediaRecorder(this.mediaStream, options);
            
            let audioChunks = [];
            let isProcessing = false;
            
            this.mediaRecorder.ondataavailable = async (event) => {
                if (event.data.size > 0) {
                    audioChunks.push(event.data);
                    console.log('Audio chunk collected:', event.data.size, 'bytes');
                }
            };
            
            this.mediaRecorder.onstop = async () => {
                if (audioChunks.length > 0 && !isProcessing) {
                    isProcessing = true;
                    console.log('Processing', audioChunks.length, 'audio chunks');
                    
                    // Create audio blob
                    const audioBlob = new Blob(audioChunks, { type: 'audio/webm;codecs=opus' });
                    
                    // Convert to base64 for sending
                    const reader = new FileReader();
                    reader.onloadend = () => {
                        const base64Audio = reader.result.split(',')[1];
                        
                        // Send to backend for STT processing
                        if (this.websocket && this.websocket.readyState === WebSocket.OPEN) {
                            this.websocket.send(JSON.stringify({
                                type: 'audio_stt',
                                audio: base64Audio,
                                format: 'webm'
                            }));
                            
                            this.updateTranscript('Processing your speech...');
                        }
                    };
                    reader.readAsDataURL(audioBlob);
                    
                    audioChunks = [];
                    isProcessing = false;
                }
            };
            
            this.mediaRecorder.onerror = (error) => {
                console.error('MediaRecorder error:', error);
                this.addToHistory('system', 'Error recording audio: ' + error.message);
            };
            
            // Record in 3-second chunks for real-time processing
            this.mediaRecorder.start();
            
            // Auto-stop after 5 seconds to process
            this.recordingTimeout = setTimeout(() => {
                if (this.mediaRecorder && this.mediaRecorder.state === 'recording') {
                    this.mediaRecorder.stop();
                    // Restart for continuous recording
                    if (this.isRecording) {
                        setTimeout(() => {
                            if (this.isRecording) {
                                this.startAudioStreaming();
                            }
                        }, 100);
                    }
                }
            }, 5000);
            
            console.log('MediaRecorder started - speak now!');
            this.updateTranscript('🎤 Listening... Speak your question');
            
        } catch (error) {
            console.error('Error starting MediaRecorder:', error);
            this.addToHistory('system', 'Error: ' + error.message);
            this.showTextInputFallback();
        }
    }
    
    stopAudioStreaming() {
        if (this.recordingTimeout) {
            clearTimeout(this.recordingTimeout);
            this.recordingTimeout = null;
        }
        
        if (this.mediaRecorder && this.mediaRecorder.state !== 'inactive') {
            this.mediaRecorder.stop();
        }
    }
    
    showTextInputFallback() {
        // Focus on text input as fallback
        this.textInput.focus();
        this.addToHistory('system', 'Voice input not available. Please use text input.');
    }
    
    stopAudioStreaming() {
        if (this.mediaRecorder && this.mediaRecorder.state !== 'inactive') {
            this.mediaRecorder.stop();
        }
    }
    
    handleMessage(message) {
        console.log('Handling message:', message);
        const { type, data } = message;
        
        switch (type) {
            case 'transcription':
                if (data.text && data.text !== 'Processing audio...') {
                    this.updateTranscript(data.text);
                    if (!data.text.includes('not yet implemented')) {
                        this.addToHistory('user', data.text);
                    }
                }
                break;
                
            case 'response_text':
                this.updateResponse(data.text);
                this.addToHistory('assistant', data.text);
                // Speak the response
                this.speak(data.text);
                break;
                
            case 'response_audio':
                this.playAudio(data.audio);
                break;
                
            case 'error':
                console.error('Server error:', data.message);
                this.updateResponse('Error: ' + data.message);
                this.addToHistory('system', 'Error: ' + data.message);
                break;
                
            default:
                console.log('Unknown message type:', type);
        }
    }
    
    updateStatus(text, connected) {
        this.statusText.textContent = text;
        if (connected) {
            this.statusIndicator.classList.add('connected');
        } else {
            this.statusIndicator.classList.remove('connected');
        }
    }
    
    updateTranscript(text) {
        this.transcriptBox.innerHTML = `<p>${this.escapeHtml(text)}</p>`;
        this.transcriptBox.scrollTop = this.transcriptBox.scrollHeight;
    }
    
    updateResponse(text) {
        this.responseBox.innerHTML = `<p>${this.escapeHtml(text)}</p>`;
        this.responseBox.scrollTop = this.responseBox.scrollHeight;
    }
    
    addToHistory(role, content) {
        const timestamp = new Date().toLocaleTimeString();
        
        this.conversationHistory.push({ role, content, timestamp });
        
        // Remove placeholder if exists
        const placeholder = this.historyBox.querySelector('.placeholder');
        if (placeholder) {
            placeholder.remove();
        }
        
        // Add message to history
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${role}`;
        messageDiv.innerHTML = `
            <div class="role">${this.capitalizeFirst(role)}</div>
            <div class="content">${this.escapeHtml(content)}</div>
            <div class="timestamp">${timestamp}</div>
        `;
        
        this.historyBox.appendChild(messageDiv);
        this.historyBox.scrollTop = this.historyBox.scrollHeight;
    }
    
    playAudio(audioData) {
        // Convert base64 audio to blob and play
        const audioBlob = this.base64ToBlob(audioData, 'audio/wav');
        const audioUrl = URL.createObjectURL(audioBlob);
        
        this.audioPlayer.src = audioUrl;
        this.audioPlayer.play();
        
        this.audioPlayer.onended = () => {
            URL.revokeObjectURL(audioUrl);
        };
    }
    
    base64ToBlob(base64, mimeType) {
        const byteCharacters = atob(base64);
        const byteNumbers = new Array(byteCharacters.length);
        
        for (let i = 0; i < byteCharacters.length; i++) {
            byteNumbers[i] = byteCharacters.charCodeAt(i);
        }
        
        const byteArray = new Uint8Array(byteNumbers);
        return new Blob([byteArray], { type: mimeType });
    }
    
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
    
    capitalizeFirst(str) {
        return str.charAt(0).toUpperCase() + str.slice(1);
    }
}

// Initialize the application
document.addEventListener('DOMContentLoaded', () => {
    window.voxmedClient = new VoxMedClient();
    console.log('VoxMed AI Client initialized');
});
