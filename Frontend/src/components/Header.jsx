/**
 * Header Component
 */
import { Bot, RefreshCw, Settings, Moon, Sun } from 'lucide-react';

export function Header({ onReset, isDark = true, onToggleTheme }) {
  return (
    <header className="bg-gray-800/50 border-b border-gray-700/50 px-6 py-4">
      <div className="flex items-center justify-between max-w-7xl mx-auto">
        {/* Logo */}
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center">
            <Bot size={24} className="text-white" />
          </div>
          <div>
            <h1 className="text-lg font-semibold text-white">Voice Agent</h1>
            <p className="text-xs text-gray-500">Multi-Agent Assistant</p>
          </div>
        </div>

        {/* Actions */}
        <div className="flex items-center gap-2">
          <button
            onClick={onReset}
            className="p-2.5 rounded-lg bg-gray-700/50 hover:bg-gray-700 text-gray-400 hover:text-white transition-colors"
            title="Reset Conversation"
          >
            <RefreshCw size={18} />
          </button>

          <button
            onClick={onToggleTheme}
            className="p-2.5 rounded-lg bg-gray-700/50 hover:bg-gray-700 text-gray-400 hover:text-white transition-colors"
            title="Toggle Theme"
          >
            {isDark ? <Sun size={18} /> : <Moon size={18} />}
          </button>

          <button
            className="p-2.5 rounded-lg bg-gray-700/50 hover:bg-gray-700 text-gray-400 hover:text-white transition-colors"
            title="Settings"
          >
            <Settings size={18} />
          </button>
        </div>
      </div>
    </header>
  );
}

export default Header;
