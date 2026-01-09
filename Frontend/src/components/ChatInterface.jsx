/**
 * Chat Interface - Message display and input
 */
import { useState, useRef, useEffect } from 'react';
import { Send, Loader2, Bot, User, Volume2, VolumeX } from 'lucide-react';

// TTS API URL - use backend proxy to avoid CORS issues
const TTS_API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000') + '/tts';

// Current audio element for playback control
let currentAudio = null;

// TTS function using custom API
async function speakText(text, emotion = 'neutral') {
  // Remove emotion tags from text
  const cleanText = text.replace(/^\[?(EXCITED|HAPPY|SAD|ANGRY|CALM|FRIENDLY|NEUTRAL|PROFESSIONAL)\]?\s*/i, '');

  if (!cleanText.trim()) return;

  console.log('Speaking via custom TTS:', cleanText.substring(0, 50) + '...', 'Emotion:', emotion);

  // Stop any current playback
  if (currentAudio) {
    currentAudio.pause();
    currentAudio = null;
  }

  try {
    // Call custom TTS API
    const response = await fetch(TTS_API_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        text: cleanText,
        emotion: emotion?.toLowerCase() || 'friendly'
      })
    });

    if (!response.ok) {
      console.error('TTS API error:', response.status);
      // Fallback to browser TTS
      speakTextBrowser(cleanText, emotion);
      return;
    }

    // Get audio blob and play
    const audioBlob = await response.blob();
    const audioUrl = URL.createObjectURL(audioBlob);

    currentAudio = new Audio(audioUrl);
    currentAudio.onended = () => {
      URL.revokeObjectURL(audioUrl);
      console.log('TTS playback ended');
    };
    currentAudio.onerror = (e) => {
      console.error('Audio playback error:', e);
      URL.revokeObjectURL(audioUrl);
    };

    console.log('TTS playing audio...');
    await currentAudio.play();

  } catch (error) {
    console.error('TTS API call failed:', error);
    // Fallback to browser TTS
    speakTextBrowser(cleanText, emotion);
  }
}

// Browser TTS fallback
function speakTextBrowser(text, emotion = 'neutral') {
  if (!('speechSynthesis' in window)) {
    console.warn('Speech synthesis not supported');
    return;
  }

  console.log('Fallback to browser TTS');

  const utterance = new SpeechSynthesisUtterance(text);

  const emotionSettings = {
    happy: { rate: 1.1, pitch: 1.2 },
    friendly: { rate: 1.0, pitch: 1.1 },
    excited: { rate: 1.15, pitch: 1.3 },
    professional: { rate: 0.95, pitch: 1.0 },
    calm: { rate: 0.9, pitch: 0.95 },
    neutral: { rate: 1.0, pitch: 1.0 },
  };

  const settings = emotionSettings[emotion?.toLowerCase()] || emotionSettings.neutral;
  utterance.rate = settings.rate;
  utterance.pitch = settings.pitch;
  utterance.volume = 1.0;

  const voices = speechSynthesis.getVoices();
  const preferredVoice = voices.find(v =>
    v.name.includes('Zira') || v.name.includes('Google') || v.lang.startsWith('en')
  ) || voices[0];

  if (preferredVoice) utterance.voice = preferredVoice;

  speechSynthesis.cancel();
  speechSynthesis.speak(utterance);
}

// Stop TTS playback
function stopSpeaking() {
  if (currentAudio) {
    currentAudio.pause();
    currentAudio = null;
  }
  if ('speechSynthesis' in window) {
    speechSynthesis.cancel();
  }
}

function Message({ message, isUser }) {
  return (
    <div className={`flex gap-3 ${isUser ? 'flex-row-reverse' : ''}`}>
      {/* Avatar */}
      <div className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center ${
        isUser ? 'bg-blue-500' : 'bg-gray-700'
      }`}>
        {isUser ? (
          <User size={16} className="text-white" />
        ) : message.emoji ? (
          <span className="text-sm">{message.emoji}</span>
        ) : (
          <Bot size={16} className="text-gray-300" />
        )}
      </div>

      {/* Message Content */}
      <div className={`flex-1 max-w-[80%] ${isUser ? 'text-right' : ''}`}>
        {/* Agent name for assistant messages */}
        {!isUser && message.agent && (
          <div className="text-xs text-gray-500 mb-1 flex items-center gap-2">
            <span className="capitalize">{message.agent.replace(/_/g, ' ')}</span>
            {message.emotion && (
              <span className="text-gray-600">• {message.emotion}</span>
            )}
          </div>
        )}

        {/* Message bubble */}
        <div className={`inline-block px-4 py-2.5 rounded-2xl ${
          isUser
            ? 'bg-blue-500 text-white rounded-br-md'
            : 'bg-gray-700/50 text-gray-100 rounded-bl-md'
        }`}>
          <p className="text-sm whitespace-pre-wrap">{message.content}</p>
        </div>

        {/* Timestamp */}
        {message.timestamp && (
          <div className="text-xs text-gray-600 mt-1">
            {new Date(message.timestamp).toLocaleTimeString([], {
              hour: '2-digit',
              minute: '2-digit'
            })}
          </div>
        )}
      </div>
    </div>
  );
}

function TypingIndicator() {
  return (
    <div className="flex gap-3">
      <div className="flex-shrink-0 w-8 h-8 rounded-full bg-gray-700 flex items-center justify-center">
        <Bot size={16} className="text-gray-300" />
      </div>
      <div className="bg-gray-700/50 rounded-2xl rounded-bl-md px-4 py-3">
        <div className="flex gap-1">
          <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
          <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
          <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
        </div>
      </div>
    </div>
  );
}

export function ChatInterface({ messages, onSend, isLoading, error }) {
  const [input, setInput] = useState('');
  const [ttsEnabled, setTtsEnabled] = useState(true);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);
  const lastMessageCountRef = useRef(0);

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  // Speak new assistant messages
  useEffect(() => {
    if (!ttsEnabled) return;
    if (messages.length > lastMessageCountRef.current) {
      const lastMessage = messages[messages.length - 1];
      if (lastMessage.role === 'assistant') {
        speakText(lastMessage.content, lastMessage.emotion);
      }
    }
    lastMessageCountRef.current = messages.length;
  }, [messages, ttsEnabled]);

  // Handle send
  const handleSend = () => {
    if (input.trim() && !isLoading) {
      onSend(input.trim());
      setInput('');
    }
  };

  // Handle key press
  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex flex-col h-full bg-gray-800/30 rounded-2xl border border-gray-700/50">
      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-center">
            <div className="w-16 h-16 rounded-full bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center mb-4">
              <Bot size={32} className="text-white" />
            </div>
            <h3 className="text-lg font-medium text-white mb-2">
              Welcome to Voice Agent
            </h3>
            <p className="text-sm text-gray-400 max-w-sm">
              Start a conversation by typing a message or using voice input.
              I can help with HR, IT Support, and Customer Care inquiries.
            </p>
          </div>
        ) : (
          messages.map((message, index) => (
            <Message
              key={index}
              message={message}
              isUser={message.role === 'user'}
            />
          ))
        )}

        {isLoading && <TypingIndicator />}

        <div ref={messagesEndRef} />
      </div>

      {/* Error Display */}
      {error && (
        <div className="mx-4 mb-2 px-4 py-2 bg-red-500/10 border border-red-500/30 rounded-lg">
          <p className="text-sm text-red-400">{error}</p>
        </div>
      )}

      {/* Input Area */}
      <div className="p-4 border-t border-gray-700/50">
        <div className="flex gap-2">
          {/* TTS Toggle */}
          <button
            onClick={() => {
              setTtsEnabled(!ttsEnabled);
              if (ttsEnabled) stopSpeaking();
            }}
            className={`px-3 py-3 rounded-xl transition-colors flex items-center justify-center ${
              ttsEnabled
                ? 'bg-green-500/20 text-green-400 border border-green-500/30'
                : 'bg-gray-700/50 text-gray-500 border border-gray-600/50'
            }`}
            title={ttsEnabled ? 'Voice enabled - click to mute' : 'Voice disabled - click to enable'}
          >
            {ttsEnabled ? <Volume2 size={20} /> : <VolumeX size={20} />}
          </button>

          <input
            ref={inputRef}
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Type your message..."
            disabled={isLoading}
            className="flex-1 bg-gray-700/50 border border-gray-600/50 rounded-xl px-4 py-3 text-white placeholder-gray-500 focus:outline-none focus:border-blue-500/50 focus:ring-1 focus:ring-blue-500/50 transition-all disabled:opacity-50"
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || isLoading}
            className="px-4 py-3 bg-blue-500 hover:bg-blue-600 disabled:bg-gray-600 disabled:cursor-not-allowed rounded-xl text-white transition-colors flex items-center justify-center"
          >
            {isLoading ? (
              <Loader2 size={20} className="animate-spin" />
            ) : (
              <Send size={20} />
            )}
          </button>
        </div>
      </div>
    </div>
  );
}

export default ChatInterface;
