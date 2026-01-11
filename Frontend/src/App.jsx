/**
 * Voice Agent - Single Page Layout with Sidebar
 * Now using LiveKit only (WebSocket mode commented out)
 */
import { useState, useCallback, useRef, useEffect } from 'react';
import {
  Settings, Mic, MicOff, Send,
  User, Headphones, Monitor, MessageSquare, ChevronLeft, ChevronRight,
  Radio, Wifi
} from 'lucide-react';
import { useVoiceAgent } from './hooks/useVoiceAgent';
import { useVoiceRecorder } from './hooks/useVoiceRecorder';
import { useVoiceLiveKit } from './hooks/useVoiceLiveKit';
import { setAgent, getLiveKitStatus } from './services/api';
import './App.css';

// Agent definitions - only the 4 correct agents
const AGENTS = [
  { id: 'hr', name: 'HR Agent', icon: User, description: 'Leave, policies, payroll', color: 'from-blue-500 to-indigo-600' },
  { id: 'it_support', name: 'IT Support', icon: Monitor, description: 'Technical issues, VPN, tickets', color: 'from-emerald-500 to-teal-600' },
  { id: 'receptionist', name: 'Receptionist', icon: Headphones, description: 'General inquiries, routing', color: 'from-fuchsia-500 to-pink-600' },
  { id: 'customer_care', name: 'Customer Care', icon: MessageSquare, description: 'Feedback, complaints', color: 'from-orange-500 to-amber-600' },
];

// Sidebar Component
function Sidebar({ selectedAgent, onSelectAgent, isCollapsed, onToggleCollapse, voiceMode, onVoiceModeChange, isLiveKitAvailable }) {
  return (
    <div className={`
      h-full bg-[#0d0d14] border-r border-[#1a1a2a] flex flex-col transition-all duration-300
      ${isCollapsed ? 'w-20' : 'w-72'}
    `}>
      {/* Header */}
      <div className="p-4 border-b border-[#1a1a2a] flex items-center justify-between">
        {!isCollapsed && (
          <div>
            <h1 className="text-lg font-semibold text-white">Voice Agent</h1>
            <p className="text-xs text-gray-500">Select an agent</p>
          </div>
        )}
        <button
          onClick={onToggleCollapse}
          className="w-8 h-8 rounded-lg bg-[#1a1a24] border border-[#2a2a3a] flex items-center justify-center text-gray-400 hover:text-white hover:bg-[#22222e] transition-colors"
        >
          {isCollapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
        </button>
      </div>

      {/* Agent List */}
      <div className="flex-1 p-3 space-y-2 overflow-y-auto">
        {AGENTS.map((agent) => {
          const Icon = agent.icon;
          const isSelected = selectedAgent === agent.id;
          return (
            <button
              key={agent.id}
              onClick={() => onSelectAgent(agent.id)}
              className={`
                w-full flex items-center gap-3 p-3 rounded-xl cursor-pointer transition-all duration-200
                ${isSelected
                  ? 'bg-gradient-to-r ' + agent.color + ' shadow-lg'
                  : 'bg-[#1a1a24] border border-[#2a2a3a] hover:bg-[#22222e] hover:border-[#3a3a4a]'
                }
              `}
            >
              <div className={`
                w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0
                ${isSelected ? 'bg-white/20 text-white' : 'bg-[#12121a] text-gray-400'}
              `}>
                <Icon size={20} />
              </div>
              {!isCollapsed && (
                <div className="text-left flex-1 min-w-0">
                  <p className={`text-sm font-medium truncate ${isSelected ? 'text-white' : 'text-white'}`}>
                    {agent.name}
                  </p>
                  <p className={`text-xs truncate ${isSelected ? 'text-white/70' : 'text-gray-500'}`}>
                    {agent.description}
                  </p>
                </div>
              )}
            </button>
          );
        })}
      </div>

      {/* Footer - Voice Mode Toggle & Settings */}
      <div className="p-4 border-t border-[#1a1a2a] space-y-2">
        {/* Voice Mode Toggle */}
        <div className={`
          flex items-center gap-2 p-2 rounded-xl bg-[#1a1a24] border border-[#2a2a3a]
          ${isCollapsed ? 'justify-center' : ''}
        `}>
          <button
            onClick={() => onVoiceModeChange('websocket')}
            className={`
              flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all
              ${voiceMode === 'websocket'
                ? 'bg-gradient-to-r from-fuchsia-500 to-pink-500 text-white'
                : 'text-gray-400 hover:text-white hover:bg-[#22222e]'
              }
              ${isCollapsed ? 'p-2' : ''}
            `}
            title="WebSocket Mode"
          >
            <Wifi size={14} />
            {!isCollapsed && <span>WS</span>}
          </button>
          <button
            onClick={() => isLiveKitAvailable && onVoiceModeChange('livekit')}
            disabled={!isLiveKitAvailable}
            className={`
              flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all
              ${voiceMode === 'livekit'
                ? 'bg-gradient-to-r from-cyan-500 to-teal-500 text-white'
                : isLiveKitAvailable
                  ? 'text-gray-400 hover:text-white hover:bg-[#22222e]'
                  : 'text-gray-600 cursor-not-allowed'
              }
              ${isCollapsed ? 'p-2' : ''}
            `}
            title={isLiveKitAvailable ? "LiveKit Mode (WebRTC)" : "LiveKit not configured"}
          >
            <Radio size={14} />
            {!isCollapsed && <span>LK</span>}
          </button>
        </div>

        {!isCollapsed && (
          <p className="text-[10px] text-center text-gray-500">
            {voiceMode === 'livekit' ? 'LiveKit WebRTC' : 'WebSocket + VAD'}
          </p>
        )}

        <button className={`
          w-full flex items-center justify-center gap-2 p-3 rounded-xl
          bg-[#1a1a24] border border-[#2a2a3a] text-gray-400 hover:text-white hover:bg-[#22222e] transition-colors
        `}>
          <Settings size={18} />
          {!isCollapsed && <span className="text-sm">Settings</span>}
        </button>
      </div>
    </div>
  );
}

// Voice Orb Component - Organic flowing design
function VoiceOrb({ isListening, isSpeaking, onClick, agentColor }) {
  return (
    <div className="flex flex-col items-center justify-center py-6">
      <div
        onClick={onClick}
        className="w-56 h-56 lg:w-64 lg:h-64 relative flex items-center justify-center cursor-pointer"
      >
        {/* Outer glow - large diffuse */}
        <div className={`
          absolute w-[140%] h-[140%] rounded-full blur-[60px] transition-all duration-500
          ${isListening
            ? 'bg-[radial-gradient(ellipse_at_center,rgba(34,211,238,0.5)_0%,rgba(168,85,247,0.4)_40%,rgba(217,70,239,0.2)_70%,transparent_100%)] scale-110'
            : isSpeaking
              ? 'bg-[radial-gradient(ellipse_at_center,rgba(236,72,153,0.5)_0%,rgba(217,70,239,0.4)_40%,rgba(168,85,247,0.2)_70%,transparent_100%)] scale-105'
              : 'bg-[radial-gradient(ellipse_at_center,rgba(217,70,239,0.35)_0%,rgba(168,85,247,0.25)_40%,rgba(34,211,238,0.15)_70%,transparent_100%)]'
          }
        `}></div>

        {/* Animated glow rings */}
        <div className="absolute w-[120%] h-[120%] rounded-full border border-fuchsia-500/10 animate-[pulse_3s_ease-in-out_infinite]"></div>
        <div className="absolute w-[115%] h-[115%] rounded-full border border-purple-500/15 animate-[pulse_3s_ease-in-out_infinite_0.5s]"></div>

        {/* Outer rotating ring with gradient */}
        <div
          className="absolute w-full h-full rounded-full animate-[spin_12s_linear_infinite]"
          style={{
            background: 'conic-gradient(from 0deg, transparent, rgba(34, 211, 238, 0.3), transparent, rgba(168, 85, 247, 0.3), transparent, rgba(217, 70, 239, 0.3), transparent)',
            WebkitMaskImage: 'radial-gradient(circle, transparent 45%, black 46%, black 49%, transparent 50%)',
            maskImage: 'radial-gradient(circle, transparent 45%, black 46%, black 49%, transparent 50%)'
          }}
        ></div>

        {/* Second rotating ring - opposite direction */}
        <div
          className="absolute w-[92%] h-[92%] rounded-full animate-[spin_8s_linear_infinite_reverse]"
          style={{
            background: 'conic-gradient(from 180deg, transparent, rgba(217, 70, 239, 0.4), transparent, rgba(236, 72, 153, 0.4), transparent)',
            WebkitMaskImage: 'radial-gradient(circle, transparent 46%, black 47%, black 50%, transparent 51%)',
            maskImage: 'radial-gradient(circle, transparent 46%, black 47%, black 50%, transparent 51%)'
          }}
        ></div>

        {/* Inner rotating ring */}
        <div
          className="absolute w-[80%] h-[80%] rounded-full animate-[spin_6s_linear_infinite]"
          style={{
            background: 'conic-gradient(from 90deg, transparent, rgba(168, 85, 247, 0.5), transparent, rgba(34, 211, 238, 0.3), transparent)',
            WebkitMaskImage: 'radial-gradient(circle, transparent 44%, black 45%, black 48%, transparent 49%)',
            maskImage: 'radial-gradient(circle, transparent 44%, black 45%, black 48%, transparent 49%)'
          }}
        ></div>

        {/* Core orb with organic gradient */}
        <div className={`
          w-[65%] h-[65%] rounded-full relative z-10 flex items-center justify-center
          transition-all duration-300
          ${isListening ? 'scale-105' : isSpeaking ? 'scale-110' : 'scale-100'}
        `}>
          {/* Core background with layered gradients */}
          <div className="absolute inset-0 rounded-full bg-[radial-gradient(circle_at_30%_25%,rgba(217,70,239,0.6)_0%,rgba(168,85,247,0.4)_30%,rgba(88,28,135,0.3)_60%,rgba(15,10,25,0.8)_100%)]"></div>

          {/* Highlight layer */}
          <div className="absolute inset-0 rounded-full bg-[radial-gradient(circle_at_70%_75%,rgba(34,211,238,0.25)_0%,transparent_50%)]"></div>

          {/* Top highlight */}
          <div className="absolute inset-0 rounded-full bg-[radial-gradient(circle_at_30%_20%,rgba(255,255,255,0.15)_0%,transparent_40%)]"></div>

          {/* Microphone icon */}
          <Mic size={28} className={`
            relative z-10 transition-all duration-300
            ${isListening ? 'text-cyan-400' : isSpeaking ? 'text-fuchsia-400' : 'text-white/70'}
          `} />
        </div>

        {/* Floating particles effect */}
        <div className="absolute w-2 h-2 rounded-full bg-fuchsia-500/60 animate-[float_4s_ease-in-out_infinite]" style={{ top: '15%', left: '20%' }}></div>
        <div className="absolute w-1.5 h-1.5 rounded-full bg-cyan-400/50 animate-[float_5s_ease-in-out_infinite_1s]" style={{ top: '25%', right: '15%' }}></div>
        <div className="absolute w-1 h-1 rounded-full bg-purple-500/60 animate-[float_3.5s_ease-in-out_infinite_0.5s]" style={{ bottom: '20%', left: '25%' }}></div>
        <div className="absolute w-1.5 h-1.5 rounded-full bg-pink-500/50 animate-[float_4.5s_ease-in-out_infinite_1.5s]" style={{ bottom: '30%', right: '20%' }}></div>
      </div>

      {/* Status text */}
      <p className={`mt-4 text-sm font-medium transition-colors duration-300 ${
        isListening ? 'text-cyan-400' : isSpeaking ? 'text-fuchsia-400' : 'text-gray-500'
      }`}>
        {isListening ? 'Listening...' : isSpeaking ? 'Speaking...' : 'Tap to speak'}
      </p>
    </div>
  );
}

// Main Content Area
function MainContent({
  messages,
  isListening,
  isSpeaking,
  isLoading,
  selectedAgent,
  interimTranscript,
  onToggleListening,
  onSend
}) {
  const [input, setInput] = useState('');
  const messagesEndRef = useRef(null);

  const currentAgentInfo = AGENTS.find(a => a.id === selectedAgent);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = () => {
    if (input.trim()) {
      onSend(input.trim());
      setInput('');
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const lastMessage = messages.length > 0 ? messages[messages.length - 1] : null;

  return (
    <div className="flex-1 flex flex-col h-full overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-[#1a1a2a] bg-[#0a0a0f]/80 backdrop-blur-sm">
        <div className="flex items-center gap-3">
          {currentAgentInfo && (
            <>
              <div className={`w-10 h-10 rounded-xl bg-gradient-to-r ${currentAgentInfo.color} flex items-center justify-center`}>
                <currentAgentInfo.icon size={20} className="text-white" />
              </div>
              <div>
                <h2 className="text-white font-medium">{currentAgentInfo.name}</h2>
                <p className={`text-xs ${isListening ? 'text-cyan-400' : 'text-gray-500'}`}>
                  {isListening ? 'Listening...' : currentAgentInfo.description}
                </p>
              </div>
            </>
          )}
        </div>
        <div className="flex items-center gap-2">
          <div className={`w-2 h-2 rounded-full ${isListening ? 'bg-cyan-400 animate-pulse' : 'bg-gray-600'}`}></div>
          <span className="text-xs text-gray-500">{isListening ? 'Active' : 'Ready'}</span>
        </div>
      </div>

      {/* Main Area - Voice Orb & Transcript */}
      <div className="flex-1 flex flex-col items-center justify-center p-6 overflow-y-auto">
        {/* Voice Orb */}
        <VoiceOrb
          isListening={isListening}
          isSpeaking={isSpeaking}
          onClick={onToggleListening}
          agentColor={currentAgentInfo?.color}
        />

        {/* Transcript Display */}
        <div className="w-full max-w-lg text-center min-h-24 px-4 mt-4">
          {interimTranscript ? (
            <p className="text-base text-gray-400 italic">{interimTranscript}</p>
          ) : lastMessage ? (
            <div className="space-y-2">
              <p className="text-xs text-gray-500 uppercase tracking-wider">
                {lastMessage.role === 'user' ? 'You said' : currentAgentInfo?.name || 'Agent'}
              </p>
              <p className="text-lg leading-relaxed text-white">
                {lastMessage.content.split(' ').slice(0, 8).join(' ')}
                {lastMessage.content.split(' ').length > 8 && (
                  <span className="text-cyan-400"> {lastMessage.content.split(' ').slice(8, 12).join(' ')}</span>
                )}
                {lastMessage.content.split(' ').length > 12 && (
                  <span> {lastMessage.content.split(' ').slice(12).join(' ')}</span>
                )}
              </p>
            </div>
          ) : (
            <p className="text-lg text-white/50">Tap the orb or type to start</p>
          )}

          {isLoading && (
            <div className="flex gap-1 justify-center py-2 mt-2">
              <span className="w-2 h-2 rounded-full bg-fuchsia-500 animate-bounce" style={{ animationDelay: '0ms' }}></span>
              <span className="w-2 h-2 rounded-full bg-fuchsia-500 animate-bounce" style={{ animationDelay: '150ms' }}></span>
              <span className="w-2 h-2 rounded-full bg-fuchsia-500 animate-bounce" style={{ animationDelay: '300ms' }}></span>
            </div>
          )}
        </div>

        {/* Voice Controls */}
        <div className="flex items-center justify-center gap-6 py-6">
          <button className="w-12 h-12 rounded-full border border-[#2a2a3a] bg-[#1a1a24] flex items-center justify-center text-gray-400 hover:bg-[#22222e] hover:text-white transition-colors">
            <Settings size={20} />
          </button>
          <button
            onClick={onToggleListening}
            className={`
              w-16 h-16 rounded-full flex items-center justify-center text-white transition-all duration-200
              ${isListening
                ? 'bg-gradient-to-r from-cyan-400 to-cyan-500 shadow-[0_8px_24px_rgba(34,211,238,0.4)]'
                : 'bg-gradient-to-r from-fuchsia-500 to-pink-500 hover:scale-105 hover:shadow-[0_8px_24px_rgba(217,70,239,0.4)]'
              }
            `}
          >
            {isListening ? <MicOff size={24} /> : <Mic size={24} />}
          </button>
          <div className="w-12 h-12"></div> {/* Spacer for balance */}
        </div>
      </div>

      {/* Text Input */}
      <div className="px-6 py-4 border-t border-[#1a1a2a] bg-[#0a0a0f]/80 backdrop-blur-sm">
        <div className="flex gap-3 items-center max-w-2xl mx-auto">
          <input
            type="text"
            placeholder={`Message ${currentAgentInfo?.name || 'Agent'}...`}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            className="flex-1 py-3.5 px-5 rounded-2xl border border-[#2a2a3a] bg-[#1a1a24] text-white text-[15px] outline-none focus:border-fuchsia-500 transition-colors placeholder:text-gray-500"
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || isLoading}
            className="w-12 h-12 rounded-xl bg-gradient-to-r from-fuchsia-500 to-pink-500 flex items-center justify-center text-white hover:scale-105 transition-transform disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:scale-100"
          >
            <Send size={20} />
          </button>
        </div>
      </div>

      {/* Hidden messages ref for scroll */}
      <div ref={messagesEndRef} />
    </div>
  );
}

// Main App
function App() {
  const [selectedAgent, setSelectedAgent] = useState('receptionist');
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
  const [voiceMode, setVoiceMode] = useState('websocket');
  const [isLiveKitAvailable, setIsLiveKitAvailable] = useState(false);

  // Check LiveKit availability
  useEffect(() => {
    getLiveKitStatus()
      .then(status => {
        console.log('[App] LiveKit status:', status);
        setIsLiveKitAvailable(status.configured);
      })
      .catch(err => {
        console.warn('[App] LiveKit status check failed:', err);
        setIsLiveKitAvailable(false);
      });
  }, []);

  // WebSocket voice agent hook
  const wsVoice = useVoiceAgent('default');

  // LiveKit voice agent hook
  const lkVoice = useVoiceLiveKit('default');

  // Use appropriate voice system based on mode
  const {
    isConnected,
    isConnecting,
    isListening: lkIsListening,
    isSpeaking,
    isAgentSpeaking,
    currentAgent,
    messages,
    reset,
    connect,
    disconnect,
    toggleListening: lkToggleListening,
  } = voiceMode === 'livekit' ? lkVoice : wsVoice;

  // WebSocket send and stopSpeaking
  const send = wsVoice.send;
  const stopSpeaking = wsVoice.stopSpeaking || (() => {});

  // Sync sidebar selection with backend's current agent when routing happens
  useEffect(() => {
    console.log('[App] currentAgent changed:', currentAgent?.id, 'selectedAgent:', selectedAgent);
    if (currentAgent?.id && currentAgent.id !== selectedAgent) {
      console.log('[App] Updating sidebar to:', currentAgent.id);
      setSelectedAgent(currentAgent.id);
    }
  }, [currentAgent?.id, selectedAgent]);

  // Handle transcript from voice recorder
  const handleTranscript = useCallback((transcript) => {
    if (transcript.trim()) {
      send(transcript);
    }
  }, [send]);

  // Voice recorder for WebSocket mode
  const voiceRecorder = useVoiceRecorder(handleTranscript);

  // Mode-based listening state
  const isListening = voiceMode === 'livekit' ? lkIsListening : voiceRecorder.isListening;
  const interimTranscript = voiceMode === 'livekit' ? '' : voiceRecorder.interimTranscript;

  // Mode-based toggle
  const toggleListening = useCallback(() => {
    if (voiceMode === 'livekit') {
      lkToggleListening();
    } else {
      voiceRecorder.toggleListening();
    }
  }, [voiceMode, lkToggleListening, voiceRecorder]);

  // Handle voice mode change
  const handleVoiceModeChange = useCallback((mode) => {
    if (mode === voiceMode) return;
    console.log('[App] Switching voice mode to:', mode);
    if (voiceMode === 'livekit' && lkVoice.isConnected) {
      lkVoice.disconnect();
    } else if (voiceMode === 'websocket' && voiceRecorder.isListening) {
      voiceRecorder.toggleListening();
    }
    setVoiceMode(mode);
  }, [voiceMode, lkVoice, voiceRecorder]);

  // Handle agent selection
  const handleAgentSelect = async (agentId) => {
    if (agentId !== selectedAgent) {
      setSelectedAgent(agentId);
      reset(); // Reset conversation when switching agents

      try {
        // Set the agent on the backend
        await setAgent('default', agentId);
        console.log('[Agent] Switched to:', agentId);

        // Send greeting message in WebSocket mode
        if (voiceMode === 'websocket') {
          setTimeout(() => {
            const agentMessages = {
              'hr': 'Hello, I need help with HR matters',
              'it_support': 'Hello, I need IT support',
              'receptionist': 'Hello',
              'customer_care': 'Hello, I have some feedback'
            };
            send(agentMessages[agentId] || 'Hello');
          }, 200);
        }
      } catch (err) {
        console.error('[Agent] Failed to switch agent:', err);
      }
    }
  };

  return (
    <div className="h-screen flex bg-[#0a0a0f] bg-[radial-gradient(ellipse_at_50%_0%,rgba(168,85,247,0.15)_0%,transparent_50%),radial-gradient(ellipse_at_80%_20%,rgba(34,211,238,0.1)_0%,transparent_40%),radial-gradient(ellipse_at_20%_80%,rgba(217,70,239,0.1)_0%,transparent_40%)]">
      {/* Sidebar */}
      <Sidebar
        selectedAgent={selectedAgent}
        onSelectAgent={handleAgentSelect}
        isCollapsed={isSidebarCollapsed}
        onToggleCollapse={() => setIsSidebarCollapsed(!isSidebarCollapsed)}
        voiceMode={voiceMode}
        onVoiceModeChange={handleVoiceModeChange}
        isLiveKitAvailable={isLiveKitAvailable}
      />

      {/* Main Content */}
      <MainContent
        messages={messages}
        isListening={isListening}
        isSpeaking={isSpeaking || isAgentSpeaking}
        isLoading={isConnecting}
        selectedAgent={selectedAgent}
        interimTranscript={interimTranscript}
        onToggleListening={toggleListening}
        onSend={send}
      />

      {/* Connection Indicator */}
      {voiceMode === 'livekit' && (
        <div className={`
          fixed bottom-4 right-4 px-3 py-1.5 rounded-full text-xs font-medium
          ${isConnected
            ? 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/30'
            : isConnecting
              ? 'bg-yellow-500/20 text-yellow-400 border border-yellow-500/30'
              : 'bg-gray-500/20 text-gray-400 border border-gray-500/30'
          }
        `}>
          <span className={`inline-block w-2 h-2 rounded-full mr-2 ${
            isConnected ? 'bg-cyan-400' : isConnecting ? 'bg-yellow-400 animate-pulse' : 'bg-gray-400'
          }`}></span>
          {isConnected ? 'LiveKit Connected' : isConnecting ? 'Connecting...' : 'Click mic to connect'}
        </div>
      )}
    </div>
  );
}

export default App;
