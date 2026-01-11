/**
 * LiveKit Voice Agent Hook
 *
 * Connects to LiveKit room for real-time WebRTC voice communication
 * with the multi-agent voice system.
 */
import { useState, useEffect, useCallback, useRef } from 'react';

// LiveKit room connection
let Room = null;
let RoomEvent = null;

// Dynamic import for LiveKit (since it may not be installed)
async function loadLiveKit() {
  try {
    const livekit = await import('livekit-client');
    Room = livekit.Room;
    RoomEvent = livekit.RoomEvent;
    return true;
  } catch (e) {
    console.warn('LiveKit client not installed. Run: npm install livekit-client');
    return false;
  }
}

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const ROOM_NAME = 'voice-agent-room';

// Clean emotion tags from response text for display
function cleanResponseText(text) {
  if (!text) return '';
  return text.replace(/\[(HAPPY|FRIENDLY|CALM|PROFESSIONAL|NEUTRAL|EXCITED|SAD)\]\s*/gi, '').trim();
}

export function useVoiceLiveKit(sessionId = 'default') {
  const [isConnected, setIsConnected] = useState(false);
  const [isConnecting, setIsConnecting] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isAgentSpeaking, setIsAgentSpeaking] = useState(false);
  const [currentAgent, setCurrentAgent] = useState({
    id: 'receptionist',
    name: 'Receptionist',
    emoji: '👋',
    emotion: 'FRIENDLY'
  });
  const [messages, setMessages] = useState([]);
  const [error, setError] = useState(null);
  const [isLiveKitAvailable, setIsLiveKitAvailable] = useState(null);
  const [audioLevel, setAudioLevel] = useState(0);

  const roomRef = useRef(null);
  const localTrackRef = useRef(null);

  // Check if LiveKit is available
  useEffect(() => {
    loadLiveKit().then(available => {
      setIsLiveKitAvailable(available);
      if (!available) {
        setError('LiveKit client not installed. Run: npm install livekit-client');
      }
    });
  }, []);

  // Generate unique room name per session
  const getRoomName = useCallback(() => {
    return `voice-session-${sessionId}-${Date.now()}`;
  }, [sessionId]);

  const roomNameRef = useRef(null);

  // Get LiveKit token from backend
  const getToken = useCallback(async () => {
    // Create unique room for this user session
    if (!roomNameRef.current) {
      roomNameRef.current = getRoomName();
    }

    const response = await fetch(`${API_BASE_URL}/livekit/token`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        identity: sessionId,
        room_name: roomNameRef.current
      })
    });

    if (!response.ok) {
      throw new Error('Failed to get LiveKit token');
    }

    return response.json();
  }, [sessionId, getRoomName]);

  // Dispatch agent to room
  const dispatchAgent = useCallback(async (roomName) => {
    try {
      console.log('[LiveKit] Dispatching agent to room:', roomName);
      const response = await fetch(`${API_BASE_URL}/livekit/dispatch`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          room_name: roomName,
          agent_name: 'multi-agent-voice-assistant'
        })
      });

      if (!response.ok) {
        const errorText = await response.text();
        console.warn('[LiveKit] Agent dispatch failed:', errorText);
        // Don't throw - agent might already be dispatched or will auto-join
      } else {
        const result = await response.json();
        console.log('[LiveKit] Agent dispatched:', result);
      }
    } catch (err) {
      console.warn('[LiveKit] Agent dispatch error:', err);
      // Continue anyway - agent might auto-join in dev mode
    }
  }, []);

  // Connect to LiveKit room
  const connect = useCallback(async () => {
    if (!isLiveKitAvailable || isConnected || isConnecting) {
      console.log('[LiveKit] Cannot connect:', {
        isLiveKitAvailable,
        isConnected,
        isConnecting
      });
      return;
    }

    console.log('[LiveKit] === Starting connection process ===');

    // Check browser microphone permissions first
    try {
      console.log('[LiveKit] Checking microphone permissions...');
      const permissionStatus = await navigator.permissions.query({ name: 'microphone' });
      console.log('[LiveKit] Microphone permission status:', permissionStatus.state);

      if (permissionStatus.state === 'denied') {
        throw new Error('Microphone permission denied. Please allow microphone access in browser settings.');
      }
    } catch (permErr) {
      console.warn('[LiveKit] Could not check permissions (may not be supported):', permErr);
    }

    // Test microphone access
    try {
      console.log('[LiveKit] Testing microphone access...');
      const testStream = await navigator.mediaDevices.getUserMedia({ audio: true });
      console.log('[LiveKit] ✓ Microphone access granted', {
        tracks: testStream.getTracks().length,
        audioTracks: testStream.getAudioTracks().length
      });
      testStream.getTracks().forEach(track => {
        console.log('[LiveKit] Audio track details:', {
          kind: track.kind,
          label: track.label,
          enabled: track.enabled,
          readyState: track.readyState,
          muted: track.muted
        });
        track.stop(); // Clean up test
      });
    } catch (mediaErr) {
      console.error('[LiveKit] ✗ Microphone access failed:', mediaErr);
      setError(`Microphone error: ${mediaErr.message}`);
      setIsConnecting(false);
      return;
    }

    setIsConnecting(true);
    setError(null);

    try {
      // Get token from backend
      console.log('[LiveKit] Requesting token from backend...');
      const { token, url } = await getToken();
      console.log('[LiveKit] ✓ Token received, URL:', url);

      // Dispatch agent to the room BEFORE connecting
      await dispatchAgent(roomNameRef.current);

      // Create room
      console.log('[LiveKit] Creating room with config:', {
        roomName: roomNameRef.current,
        adaptiveStream: true,
        dynacast: true,
        audioCaptureDefaults: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true
        }
      });

      const room = new Room({
        adaptiveStream: true,
        dynacast: true,
        audioCaptureDefaults: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true
        }
      });

      roomRef.current = room;
      console.log('[LiveKit] Room object created');

      // Set up event handlers
      room.on(RoomEvent.Connected, () => {
        console.log('[LiveKit] ✓ Connected to room');
        console.log('[LiveKit] Room details:', {
          name: room.name,
          sid: room.sid,
          localParticipant: room.localParticipant?.identity,
          participants: room.participants?.size || 0,
          remoteParticipants: room.remoteParticipants?.size || 0
        });
        setIsConnected(true);
        setIsConnecting(false);
      });

      room.on(RoomEvent.Disconnected, () => {
        console.log('[LiveKit] Disconnected from room');
        setIsConnected(false);
        setIsListening(false);
      });

      room.on(RoomEvent.TrackSubscribed, (track, publication, participant) => {
        console.log('[LiveKit] TrackSubscribed event:', {
          kind: track.kind,
          participant: participant.identity,
          trackSid: track.sid,
          isAgent: participant.identity.includes('agent')
        });

        if (track.kind === 'audio' && participant.identity.includes('agent')) {
          console.log('[LiveKit] ✓ Agent audio track received - attaching to DOM');

          try {
            const audioElement = track.attach();
            audioElement.autoplay = true;
            audioElement.playsInline = true;

            console.log('[LiveKit] Audio element created:', {
              tagName: audioElement.tagName,
              autoplay: audioElement.autoplay,
              muted: audioElement.muted,
              volume: audioElement.volume,
              readyState: audioElement.readyState,
              paused: audioElement.paused
            });

            document.body.appendChild(audioElement);
            console.log('[LiveKit] ✓ Audio element appended to DOM');

            // Monitor audio playback
            audioElement.onplay = () => console.log('[LiveKit] ✓✓✓ AUDIO PLAYING ✓✓✓');
            audioElement.onplaying = () => console.log('[LiveKit] Audio playing event');
            audioElement.onpause = () => console.log('[LiveKit] Audio paused');
            audioElement.onerror = (e) => console.error('[LiveKit] Audio error:', e);
            audioElement.onended = () => console.log('[LiveKit] Audio ended');
            audioElement.oncanplay = () => console.log('[LiveKit] Audio can play');
            audioElement.onloadeddata = () => console.log('[LiveKit] Audio data loaded');

            setIsAgentSpeaking(true);
          } catch (err) {
            console.error('[LiveKit] Failed to attach audio:', err);
          }
        }
      });

      room.on(RoomEvent.TrackUnsubscribed, (track, publication, participant) => {
        if (track.kind === 'audio' && participant.identity.includes('agent')) {
          track.detach();
          setIsAgentSpeaking(false);
        }
      });

      room.on(RoomEvent.ActiveSpeakersChanged, (speakers) => {
        const agentSpeaking = speakers.some(s => s.identity.includes('agent'));
        const userSpeaking = speakers.some(s => s.identity === sessionId);

        console.log('[LiveKit] ActiveSpeakersChanged:', {
          totalSpeakers: speakers.length,
          speakers: speakers.map(s => s.identity),
          agentSpeaking,
          userSpeaking
        });

        setIsAgentSpeaking(agentSpeaking);
        setIsSpeaking(userSpeaking);
      });

      room.on(RoomEvent.ParticipantConnected, (participant) => {
        console.log('[LiveKit] Participant joined:', {
          identity: participant.identity,
          sid: participant.sid,
          isAgent: participant.identity.includes('agent')
        });
      });

      room.on(RoomEvent.LocalTrackPublished, (publication) => {
        console.log('[LiveKit] ✓ Local track published:', {
          kind: publication.kind,
          trackSid: publication.trackSid,
          isMuted: publication.isMuted,
          source: publication.source
        });
      });

      room.on(RoomEvent.LocalTrackUnpublished, (publication) => {
        console.log('[LiveKit] Local track unpublished:', {
          kind: publication.kind,
          trackSid: publication.trackSid
        });
      });

      room.on(RoomEvent.TrackPublished, (publication, participant) => {
        console.log('[LiveKit] Remote track published:', {
          kind: publication.kind,
          participant: participant.identity,
          trackSid: publication.trackSid,
          isSubscribed: publication.isSubscribed,
          track: publication.track
        });

        // If it's an agent audio track, log more details
        if (publication.kind === 'audio' && participant.identity.includes('agent')) {
          console.log('[LiveKit] Agent audio track published - waiting for subscription...');
        }
      });

      room.on(RoomEvent.DataReceived, (payload, participant) => {
        console.log('[LiveKit] ===== DataReceived Event =====');
        console.log('[LiveKit] Payload size:', payload.byteLength, 'bytes');
        console.log('[LiveKit] From participant:', participant?.identity);

        try {
          const rawText = new TextDecoder().decode(payload);
          console.log('[LiveKit] Raw payload text:', rawText);

          const data = JSON.parse(rawText);
          console.log('[LiveKit] Parsed data:', {
            type: data.type,
            hasText: !!data.text,
            textLength: data.text?.length,
            agent: data.agent,
            emotion: data.emotion
          });

          if (data.type === 'transcription') {
            // User's speech was transcribed
            console.log('[LiveKit] ✓✓✓ USER TRANSCRIPTION ✓✓✓:', data.text);
            setMessages(prev => {
              const newMessages = [...prev, {
                role: 'user',
                content: data.text,
                timestamp: new Date().toISOString()
              }];
              console.log('[LiveKit] Messages updated, total:', newMessages.length);
              return newMessages;
            });
          } else if (data.type === 'response') {
            // Agent response
            const cleanedResponse = cleanResponseText(data.text);
            console.log('[LiveKit] ✓✓✓ AGENT RESPONSE ✓✓✓:', cleanedResponse);
            console.log('[LiveKit] Agent:', data.agent, 'Emotion:', data.emotion);

            setMessages(prev => {
              const newMessages = [...prev, {
                role: 'assistant',
                content: cleanedResponse,
                agent: data.agent || 'receptionist',
                emotion: data.emotion || 'FRIENDLY',
                timestamp: new Date().toISOString()
              }];
              console.log('[LiveKit] Messages updated, total:', newMessages.length);
              return newMessages;
            });

            if (data.agent) {
              const agentInfo = {
                id: data.agent,
                name: data.agent.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()),
                emoji: getAgentEmoji(data.agent),
                emotion: data.emotion || 'FRIENDLY'
              };
              console.log('[LiveKit] Updating current agent:', agentInfo);
              setCurrentAgent(agentInfo);
            }
          } else {
            console.warn('[LiveKit] Unknown data type:', data.type);
          }
        } catch (e) {
          console.error('[LiveKit] ✗ Failed to parse data message:', e);
          console.error('[LiveKit] Error details:', e.message, e.stack);
        }

        console.log('[LiveKit] ===== End DataReceived =====');
      });

      // Connect to room
      console.log('[LiveKit] Connecting to room...');
      await room.connect(url, token);
      console.log('[LiveKit] ✓ Room connect() call completed');

    } catch (err) {
      console.error('[LiveKit] ✗ Connection error:', err);
      console.error('[LiveKit] Error stack:', err.stack);
      setError(err.message);
      setIsConnecting(false);
    }
  }, [isLiveKitAvailable, isConnected, isConnecting, getToken, dispatchAgent, sessionId]);

  // Start listening (publish microphone)
  const startListening = useCallback(async () => {
    if (!roomRef.current || !isConnected) {
      console.warn('[LiveKit] Cannot start listening - room not connected', {
        hasRoom: !!roomRef.current,
        isConnected
      });
      return;
    }

    try {
      console.log('[LiveKit] Requesting microphone access...');

      // Enable microphone
      await roomRef.current.localParticipant.setMicrophoneEnabled(true);

      // Get the track publication
      const micTrack = roomRef.current.localParticipant.getTrackPublication('microphone');
      localTrackRef.current = micTrack;

      console.log('[LiveKit] Microphone enabled successfully', {
        track: micTrack?.track?.kind,
        trackSid: micTrack?.trackSid,
        isMuted: micTrack?.isMuted,
        isEnabled: micTrack?.track?.isEnabled,
        mediaStreamTrack: micTrack?.track?.mediaStreamTrack?.readyState
      });

      // Monitor audio levels
      if (micTrack?.track) {
        const audioTrack = micTrack.track;
        console.log('[LiveKit] Setting up audio level monitoring...');

        // Try to get audio stream
        const mediaStream = audioTrack.mediaStreamTrack;
        console.log('[LiveKit] MediaStreamTrack state:', {
          readyState: mediaStream?.readyState,
          enabled: mediaStream?.enabled,
          muted: mediaStream?.muted
        });

        // Set up audio context for level monitoring
        try {
          const audioContext = new AudioContext();
          const mediaStreamSource = audioContext.createMediaStreamSource(
            new MediaStream([mediaStream])
          );
          const analyser = audioContext.createAnalyser();
          analyser.fftSize = 256;
          mediaStreamSource.connect(analyser);

          const dataArray = new Uint8Array(analyser.frequencyBinCount);

          const checkAudioLevel = () => {
            analyser.getByteFrequencyData(dataArray);
            const average = dataArray.reduce((a, b) => a + b) / dataArray.length;
            setAudioLevel(average);

            if (average > 5) {
              console.log('[LiveKit] Audio detected - level:', average);
            }
          };

          const intervalId = setInterval(checkAudioLevel, 100);

          // Store cleanup function
          localTrackRef.current.cleanup = () => {
            clearInterval(intervalId);
            audioContext.close();
          };

          console.log('[LiveKit] Audio level monitoring active');
        } catch (audioErr) {
          console.warn('[LiveKit] Could not set up audio monitoring:', audioErr);
        }
      }

      setIsListening(true);
      console.log('[LiveKit] ✓ Microphone fully active and publishing');
    } catch (err) {
      console.error('[LiveKit] Failed to enable microphone:', err);
      console.error('[LiveKit] Error details:', {
        name: err.name,
        message: err.message,
        stack: err.stack
      });
      setError(err.message);
    }
  }, [isConnected]);

  // Stop listening
  const stopListening = useCallback(async () => {
    if (!roomRef.current) return;

    try {
      await roomRef.current.localParticipant.setMicrophoneEnabled(false);
      setIsListening(false);
      console.log('[LiveKit] Microphone disabled');
    } catch (err) {
      console.error('[LiveKit] Failed to disable microphone:', err);
    }
  }, []);

  // Toggle listening
  const toggleListening = useCallback(async () => {
    if (!isConnected) {
      await connect();
      // Wait for connection then start listening
      setTimeout(() => startListening(), 1000);
    } else if (isListening) {
      await stopListening();
    } else {
      await startListening();
    }
  }, [isConnected, isListening, connect, startListening, stopListening]);

  // Disconnect from room
  const disconnect = useCallback(async () => {
    if (roomRef.current) {
      await roomRef.current.disconnect();
      roomRef.current = null;
    }
    setIsConnected(false);
    setIsListening(false);
  }, []);

  // Reset conversation
  const reset = useCallback(() => {
    setMessages([]);
    setCurrentAgent({
      id: 'receptionist',
      name: 'Receptionist',
      emoji: '👋',
      emotion: 'FRIENDLY'
    });
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (roomRef.current) {
        roomRef.current.disconnect();
      }
    };
  }, []);

  return {
    // Connection state
    isConnected,
    isConnecting,
    isListening,
    isSpeaking,
    isAgentSpeaking,
    isLiveKitAvailable,

    // Agent state
    currentAgent,
    messages,
    error,
    audioLevel,

    // Actions
    connect,
    disconnect,
    startListening,
    stopListening,
    toggleListening,
    reset
  };
}

function getAgentEmoji(agentId) {
  const emojiMap = {
    'receptionist': '👋',
    'hr': '👔',
    'it_support': '💻',
    'customer_care': '🤝'
  };
  return emojiMap[agentId] || '🤖';
}

export default useVoiceLiveKit;
