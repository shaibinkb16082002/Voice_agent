/**
 * API Service for Voice Agent Backend
 */

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const WS_BASE_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8000';

/**
 * Fetch wrapper with error handling
 */
async function fetchAPI(endpoint, options = {}) {
  const url = `${API_BASE_URL}${endpoint}`;
  const response = await fetch(url, {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
    ...options,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }

  return response.json();
}

/**
 * Get all available agents
 */
export async function getAgents() {
  return fetchAPI('/agents');
}

/**
 * Send a chat message
 */
export async function sendMessage(message, sessionId = 'default') {
  return fetchAPI('/chat', {
    method: 'POST',
    body: JSON.stringify({ message, session_id: sessionId }),
  });
}

/**
 * Get session info
 */
export async function getSession(sessionId) {
  return fetchAPI(`/session/${sessionId}`);
}

/**
 * Get conversation history
 */
export async function getHistory(sessionId) {
  return fetchAPI(`/session/${sessionId}/history`);
}

/**
 * Reset a session
 */
export async function resetSession(sessionId) {
  return fetchAPI(`/session/${sessionId}/reset`, { method: 'POST' });
}

/**
 * Set the current agent for a session
 */
export async function setAgent(sessionId, agentId) {
  return fetchAPI(`/session/${sessionId}/agent`, {
    method: 'POST',
    body: JSON.stringify({ agent_id: agentId }),
  });
}

/**
 * Delete a session
 */
export async function deleteSession(sessionId) {
  return fetchAPI(`/session/${sessionId}`, { method: 'DELETE' });
}

/**
 * Text-to-Speech - Get audio from text
 */
export async function textToSpeech(text, emotion = 'friendly') {
  const url = `${API_BASE_URL}/tts`;

  // Clean the text - remove emotion tags like [HAPPY], [CALM], etc.
  const cleanText = text.replace(/\[(HAPPY|FRIENDLY|CALM|PROFESSIONAL|NEUTRAL|EXCITED|SAD)\]\s*/gi, '').trim();

  const response = await fetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ text: cleanText, emotion: emotion.toLowerCase() }),
  });

  if (!response.ok) {
    throw new Error(`TTS request failed: ${response.status}`);
  }

  // Return audio blob
  return response.blob();
}

/**
 * Audio player singleton for TTS playback
 */
let audioElement = null;
let currentAudioUrl = null;

export function getAudioPlayer() {
  if (!audioElement) {
    audioElement = new Audio();
    audioElement.volume = 1.0;
  }
  return audioElement;
}

/**
 * Play audio blob
 */
export function playAudioBlob(blob) {
  return new Promise((resolve, reject) => {
    // Clean up previous audio URL
    if (currentAudioUrl) {
      URL.revokeObjectURL(currentAudioUrl);
    }

    currentAudioUrl = URL.createObjectURL(blob);
    const audio = getAudioPlayer();

    const cleanup = () => {
      audio.onended = null;
      audio.onerror = null;
    };

    audio.onended = () => {
      cleanup();
      resolve();
    };

    audio.onerror = (error) => {
      cleanup();
      console.error('Audio playback error:', error);
      reject(error);
    };

    audio.src = currentAudioUrl;
    audio.load();

    // Try to play with autoplay handling
    const playPromise = audio.play();
    if (playPromise !== undefined) {
      playPromise
        .then(() => {
          console.log('[Audio] Playing TTS audio');
        })
        .catch((error) => {
          console.error('[Audio] Autoplay blocked:', error.message);
          // Audio was blocked - resolve anyway so the app continues
          cleanup();
          resolve();
        });
    }
  });
}

/**
 * Stop currently playing audio
 */
export function stopAudio() {
  const audio = getAudioPlayer();
  audio.pause();
  audio.currentTime = 0;
}

/**
 * WebSocket connection for real-time communication
 */
export class VoiceAgentWebSocket {
  constructor(sessionId = 'default') {
    this.sessionId = sessionId;
    this.ws = null;
    this.listeners = new Map();
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 5;
    this.reconnectDelay = 1000;
    this._isDisconnecting = false;
  }

  connect() {
    return new Promise((resolve, reject) => {
      // Reset disconnect flag
      this._isDisconnecting = false;

      const url = `${WS_BASE_URL}/ws/${this.sessionId}`;
      this.ws = new WebSocket(url);

      this.ws.onopen = () => {
        // Ignore if we're disconnecting (React StrictMode)
        if (this._isDisconnecting) return;

        this.reconnectAttempts = 0;
        this.emit('connected', { sessionId: this.sessionId });
        resolve(this);
      };

      this.ws.onmessage = (event) => {
        if (this._isDisconnecting) return;

        try {
          const data = JSON.parse(event.data);
          console.log('[WS Raw] Received:', data.type, 'current_agent:', data.current_agent);
          this.emit(data.type, data);
        } catch (e) {
          console.error('Failed to parse WebSocket message:', e);
        }
      };

      this.ws.onclose = (event) => {
        // Don't emit or reconnect if we intentionally disconnected
        if (this._isDisconnecting) return;

        this.emit('disconnected', { code: event.code, reason: event.reason });
        if (!event.wasClean && this.reconnectAttempts < this.maxReconnectAttempts) {
          this.reconnectAttempts++;
          setTimeout(() => this.connect(), this.reconnectDelay * this.reconnectAttempts);
        }
      };

      this.ws.onerror = (error) => {
        // Ignore errors if we're disconnecting (React StrictMode causes this)
        if (this._isDisconnecting) {
          resolve(this); // Resolve instead of reject for clean unmount
          return;
        }
        this.emit('error', { error });
        reject(error);
      };
    });
  }

  disconnect() {
    this._isDisconnecting = true;
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  send(type, content = {}) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ type, ...content }));
    }
  }

  sendMessage(content) {
    this.send('message', { content });
  }

  sendReset() {
    this.send('reset');
  }

  sendPing() {
    this.send('ping');
  }

  on(event, callback) {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, []);
    }
    this.listeners.get(event).push(callback);
    return () => this.off(event, callback);
  }

  off(event, callback) {
    if (this.listeners.has(event)) {
      const callbacks = this.listeners.get(event);
      const index = callbacks.indexOf(callback);
      if (index > -1) {
        callbacks.splice(index, 1);
      }
    }
  }

  emit(event, data) {
    if (this.listeners.has(event)) {
      this.listeners.get(event).forEach(callback => callback(data));
    }
  }

  isConnected() {
    return this.ws && this.ws.readyState === WebSocket.OPEN;
  }
}

/**
 * LiveKit API functions
 */
export async function getLiveKitToken(identity = 'user', roomName = 'voice-agent-room') {
  const response = await fetch(`${API_BASE_URL}/livekit/token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ identity, room_name: roomName })
  });

  if (!response.ok) {
    throw new Error('Failed to get LiveKit token');
  }

  return response.json();
}

export async function getLiveKitStatus() {
  return fetchAPI('/livekit/status');
}

/**
 * Dispatch agent to a LiveKit room
 */
export async function dispatchLiveKitAgent(roomName = 'voice-agent-room') {
  return fetchAPI('/livekit/dispatch', {
    method: 'POST',
    body: JSON.stringify({
      room_name: roomName,
      agent_name: 'multi-agent-voice-assistant'
    }),
  });
}

export default {
  getAgents,
  sendMessage,
  getSession,
  getHistory,
  resetSession,
  setAgent,
  deleteSession,
  textToSpeech,
  playAudioBlob,
  stopAudio,
  getAudioPlayer,
  VoiceAgentWebSocket,
  getLiveKitToken,
  getLiveKitStatus,
};
