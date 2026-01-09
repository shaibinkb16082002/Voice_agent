/**
 * Custom hook for Voice Agent functionality
 */
import { useState, useEffect, useCallback, useRef } from 'react';
import { VoiceAgentWebSocket, getAgents, sendMessage, textToSpeech, playAudioBlob, stopAudio } from '../services/api';

// Clean emotion tags from response text for display
function cleanResponseText(text) {
  if (!text) return '';
  return text.replace(/\[(HAPPY|FRIENDLY|CALM|PROFESSIONAL|NEUTRAL|EXCITED|SAD)\]\s*/gi, '').trim();
}

export function useVoiceAgent(sessionId = 'default') {
  const [isConnected, setIsConnected] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [currentAgent, setCurrentAgent] = useState({
    id: 'receptionist',
    name: 'Receptionist',
    emoji: '👋',
    emotion: 'FRIENDLY'
  });
  const [messages, setMessages] = useState([]);
  const [agents, setAgents] = useState([]);
  const [error, setError] = useState(null);
  const [transferInfo, setTransferInfo] = useState(null);

  const wsRef = useRef(null);
  const audioRef = useRef(null);
  const speakResponseRef = useRef(null);

  // Play TTS audio for a response
  const speakResponse = useCallback(async (text, emotion) => {
    console.log('[TTS] Speaking:', text.substring(0, 50) + '...', 'Emotion:', emotion);
    try {
      setIsSpeaking(true);
      const audioBlob = await textToSpeech(text, emotion);
      console.log('[TTS] Got audio blob, size:', audioBlob.size);
      await playAudioBlob(audioBlob);
      console.log('[TTS] Finished playing');
    } catch (err) {
      console.error('[TTS] Error:', err);
    } finally {
      setIsSpeaking(false);
    }
  }, []);

  // Keep ref updated with latest speakResponse
  useEffect(() => {
    speakResponseRef.current = speakResponse;
  }, [speakResponse]);

  // Stop any playing audio
  const stopSpeaking = useCallback(() => {
    stopAudio();
    setIsSpeaking(false);
  }, []);

  // Load available agents
  useEffect(() => {
    getAgents()
      .then(setAgents)
      .catch(err => console.error('Failed to load agents:', err));
  }, []);

  // WebSocket connection - handle React StrictMode double-mount
  useEffect(() => {
    let isMounted = true;
    const ws = new VoiceAgentWebSocket(sessionId);
    wsRef.current = ws;

    ws.on('connected', (data) => {
      if (!isMounted) return;
      setIsConnected(true);
      setCurrentAgent({
        id: data.current_agent || 'receptionist',
        name: data.current_agent ? data.current_agent.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()) : 'Receptionist',
        emoji: data.agent_emoji || '👋',
        emotion: 'FRIENDLY'
      });
    });

    ws.on('disconnected', () => {
      if (!isMounted) return;
      setIsConnected(false);
    });

    ws.on('response', (data) => {
      console.log('[WS] Received response:', data.response?.substring(0, 50));
      console.log('[WS] Agent in response:', data.current_agent, 'previous:', data.metadata?.previous_agent);
      if (!isMounted) {
        console.log('[WS] Component unmounted, ignoring response');
        return;
      }
      setIsLoading(false);
      console.log('[WS] Setting currentAgent to:', data.current_agent);
      setCurrentAgent({
        id: data.current_agent,
        name: data.current_agent.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()),
        emoji: data.agent_emoji,
        emotion: data.emotion
      });

      // Clean emotion tags from response for display
      const cleanedResponse = cleanResponseText(data.response);

      setMessages(prev => [...prev, {
        role: 'assistant',
        content: cleanedResponse,
        agent: data.current_agent,
        emoji: data.agent_emoji,
        emotion: data.emotion,
        timestamp: data.timestamp
      }]);

      // Play TTS audio (textToSpeech also cleans the text)
      console.log('[WS] speakResponseRef.current exists:', !!speakResponseRef.current);
      if (speakResponseRef.current) {
        speakResponseRef.current(data.response, data.emotion);
      }
    });

    ws.on('agent_transfer', (data) => {
      if (!isMounted) return;
      setTransferInfo({
        from: data.from_agent,
        to: data.to_agent,
        reason: data.reason
      });
      // Clear transfer info after 3 seconds
      setTimeout(() => {
        if (isMounted) setTransferInfo(null);
      }, 3000);
    });

    ws.on('session_reset', (data) => {
      if (!isMounted) return;
      setMessages([]);
      setCurrentAgent({
        id: 'receptionist',
        name: 'Receptionist',
        emoji: data.agent_emoji || '👋',
        emotion: 'FRIENDLY'
      });
    });

    ws.on('error', (data) => {
      if (!isMounted) return;
      setError(data.message || 'Connection error');
      setIsLoading(false);
    });

    ws.connect().catch(err => {
      if (!isMounted) return;
      console.error('WebSocket connection failed:', err);
      setIsConnected(false);
    });

    return () => {
      isMounted = false;
      ws.disconnect();
    };
  }, [sessionId]);

  // Send message
  const send = useCallback(async (message) => {
    if (!message.trim()) return;

    setIsLoading(true);
    setError(null);

    // Add user message immediately
    setMessages(prev => [...prev, {
      role: 'user',
      content: message,
      timestamp: new Date().toISOString()
    }]);

    if (wsRef.current?.isConnected()) {
      wsRef.current.sendMessage(message);
    } else {
      // Fallback to REST API
      try {
        const response = await sendMessage(message, sessionId);
        setIsLoading(false);
        setCurrentAgent({
          id: response.current_agent,
          name: response.current_agent.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()),
          emoji: response.agent_emoji,
          emotion: response.emotion
        });

        // Clean emotion tags from response for display
        const cleanedResponse = cleanResponseText(response.response);

        setMessages(prev => [...prev, {
          role: 'assistant',
          content: cleanedResponse,
          agent: response.current_agent,
          emoji: response.agent_emoji,
          emotion: response.emotion,
          timestamp: response.timestamp
        }]);

        // Play TTS audio
        speakResponse(response.response, response.emotion);
      } catch (err) {
        setError(err.message);
        setIsLoading(false);
      }
    }
  }, [sessionId, speakResponse]);

  // Reset session
  const reset = useCallback(() => {
    if (wsRef.current?.isConnected()) {
      wsRef.current.sendReset();
    }
    setMessages([]);
    setTransferInfo(null);
    setError(null);
  }, []);

  return {
    isConnected,
    isLoading,
    isSpeaking,
    currentAgent,
    messages,
    agents,
    error,
    transferInfo,
    send,
    reset,
    stopSpeaking
  };
}

export default useVoiceAgent;
