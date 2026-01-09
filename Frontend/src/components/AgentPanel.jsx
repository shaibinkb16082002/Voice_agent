/**
 * Agent Panel - Shows current agent and available agents
 */
import { User, Users, Sparkles } from 'lucide-react';

const EMOTION_COLORS = {
  EXCITED: 'text-yellow-400',
  HAPPY: 'text-green-400',
  FRIENDLY: 'text-blue-400',
  CALM: 'text-cyan-400',
  PROFESSIONAL: 'text-indigo-400',
  NEUTRAL: 'text-gray-400',
  SAD: 'text-blue-600',
  ANGRY: 'text-red-400'
};

const EMOTION_BG = {
  EXCITED: 'bg-yellow-500/10 border-yellow-500/30',
  HAPPY: 'bg-green-500/10 border-green-500/30',
  FRIENDLY: 'bg-blue-500/10 border-blue-500/30',
  CALM: 'bg-cyan-500/10 border-cyan-500/30',
  PROFESSIONAL: 'bg-indigo-500/10 border-indigo-500/30',
  NEUTRAL: 'bg-gray-500/10 border-gray-500/30',
  SAD: 'bg-blue-600/10 border-blue-600/30',
  ANGRY: 'bg-red-500/10 border-red-500/30'
};

export function AgentPanel({ currentAgent, agents, transferInfo, isConnected }) {
  const emotionColor = EMOTION_COLORS[currentAgent.emotion] || EMOTION_COLORS.NEUTRAL;
  const emotionBg = EMOTION_BG[currentAgent.emotion] || EMOTION_BG.NEUTRAL;

  return (
    <div className="bg-gray-800/50 rounded-2xl p-6 border border-gray-700/50">
      {/* Connection Status */}
      <div className="flex items-center gap-2 mb-6">
        <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-400 animate-pulse' : 'bg-red-400'}`} />
        <span className="text-xs text-gray-400">
          {isConnected ? 'Connected' : 'Disconnected'}
        </span>
      </div>

      {/* Current Agent */}
      <div className="text-center mb-8">
        <div className={`inline-flex items-center justify-center w-24 h-24 rounded-full ${emotionBg} border-2 mb-4 transition-all duration-300`}>
          <span className="text-5xl">{currentAgent.emoji}</span>
        </div>
        <h2 className="text-xl font-semibold text-white mb-1">
          {currentAgent.name}
        </h2>
        <div className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full ${emotionBg} border`}>
          <Sparkles size={12} className={emotionColor} />
          <span className={`text-xs font-medium ${emotionColor}`}>
            {currentAgent.emotion}
          </span>
        </div>
      </div>

      {/* Transfer Notification */}
      {transferInfo && (
        <div className="mb-6 p-4 bg-purple-500/10 border border-purple-500/30 rounded-xl animate-pulse">
          <div className="flex items-center gap-2 text-purple-300 mb-2">
            <Users size={16} />
            <span className="text-sm font-medium">Agent Transfer</span>
          </div>
          <p className="text-xs text-gray-400">
            Transferred from <span className="text-white">{transferInfo.from}</span> to{' '}
            <span className="text-white">{transferInfo.to}</span>
          </p>
          <p className="text-xs text-gray-500 mt-1">{transferInfo.reason}</p>
        </div>
      )}

      {/* Available Agents */}
      <div>
        <h3 className="text-sm font-medium text-gray-400 mb-3 flex items-center gap-2">
          <User size={14} />
          Available Agents
        </h3>
        <div className="space-y-2">
          {agents.map(agent => (
            <div
              key={agent.id}
              className={`p-3 rounded-xl border transition-all duration-200 ${
                agent.id === currentAgent.id
                  ? 'bg-blue-500/10 border-blue-500/30'
                  : 'bg-gray-700/30 border-gray-700/50 hover:border-gray-600'
              }`}
            >
              <div className="flex items-center gap-3">
                <span className="text-2xl">{agent.emoji}</span>
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-medium text-white truncate">
                    {agent.name}
                  </div>
                  <div className="text-xs text-gray-500 truncate">
                    {agent.specialization?.slice(0, 2).join(', ')}
                  </div>
                </div>
                {agent.id === currentAgent.id && (
                  <div className="w-2 h-2 rounded-full bg-blue-400 animate-pulse" />
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export default AgentPanel;
