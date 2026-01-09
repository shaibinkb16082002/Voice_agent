/**
 * Voice Controls - Continuous listening with Silero VAD
 */
import { Mic, MicOff, Volume2, VolumeX, Loader2, Radio } from 'lucide-react';

export function VoiceControls({
  isListening,
  isRecording, // Speech is active (detected by VAD)
  isProcessing,
  audioLevel,
  onToggleListening,
  onToggleRecording, // Backwards compatibility
  isSpeaking,
  onToggleSpeaker,
  isMuted,
  isSupported = true,
  isLoading = false,
  error
}) {
  // Use onToggleListening or fall back to onToggleRecording
  const handleToggle = onToggleListening || onToggleRecording;
  const listening = isListening !== undefined ? isListening : isRecording;

  return (
    <div className="bg-gray-800/50 rounded-2xl p-6 border border-gray-700/50">
      <h3 className="text-sm font-medium text-gray-400 mb-4">Voice Controls</h3>

      <div className="flex items-center justify-center gap-6">
        {/* Microphone Button */}
        <div className="relative">
          {/* Audio Level Ring - shows when speech detected */}
          {isRecording && (
            <div
              className="absolute inset-0 rounded-full border-4 border-green-400 animate-ping"
              style={{
                transform: `scale(${1 + audioLevel / 100})`,
                opacity: audioLevel / 100
              }}
            />
          )}

          {/* Listening indicator ring */}
          {listening && !isRecording && (
            <div className="absolute inset-0 rounded-full border-2 border-blue-400/50 animate-pulse" />
          )}

          <button
            onClick={handleToggle}
            disabled={!isSupported || isProcessing || isLoading}
            className={`relative w-16 h-16 rounded-full flex items-center justify-center transition-all duration-200 ${
              isRecording
                ? 'bg-green-500 hover:bg-green-600 scale-110'
                : isProcessing
                  ? 'bg-yellow-500'
                  : listening
                    ? 'bg-blue-500 hover:bg-blue-600'
                    : isLoading
                      ? 'bg-gray-600'
                      : 'bg-gray-700 hover:bg-gray-600'
            } ${!isSupported ? 'opacity-50 cursor-not-allowed' : ''}`}
          >
            {isLoading ? (
              <Loader2 size={24} className="text-white animate-spin" />
            ) : isProcessing ? (
              <Loader2 size={24} className="text-white animate-spin" />
            ) : isRecording ? (
              <Radio size={24} className="text-white animate-pulse" />
            ) : listening ? (
              <Mic size={24} className="text-white" />
            ) : (
              <MicOff size={24} className="text-white" />
            )}
          </button>

          <div className="text-center mt-2">
            <span className="text-xs text-gray-500">
              {isLoading
                ? 'Loading VAD...'
                : isProcessing
                  ? 'Transcribing...'
                  : isRecording
                    ? 'Speaking...'
                    : listening
                      ? 'Listening'
                      : 'Click to listen'}
            </span>
          </div>
        </div>

        {/* Speaker Button */}
        <div>
          <button
            onClick={onToggleSpeaker}
            className={`w-16 h-16 rounded-full flex items-center justify-center transition-all duration-200 ${
              isSpeaking
                ? 'bg-blue-500 hover:bg-blue-600'
                : isMuted
                  ? 'bg-gray-600 hover:bg-gray-500'
                  : 'bg-gray-700 hover:bg-gray-600'
            }`}
          >
            {isMuted ? (
              <VolumeX size={24} className="text-gray-400" />
            ) : (
              <Volume2 size={24} className={isSpeaking ? 'text-white animate-pulse' : 'text-white'} />
            )}
          </button>

          <div className="text-center mt-2">
            <span className="text-xs text-gray-500">
              {isSpeaking ? 'Speaking...' : isMuted ? 'Muted' : 'Speaker'}
            </span>
          </div>
        </div>
      </div>

      {/* Status indicator */}
      {listening && (
        <div className="mt-4 flex items-center justify-center gap-2">
          <div className={`w-2 h-2 rounded-full ${isRecording ? 'bg-green-500 animate-pulse' : 'bg-blue-500'}`} />
          <span className="text-xs text-gray-400">
            {isRecording ? 'Voice detected' : 'Waiting for speech...'}
          </span>
        </div>
      )}

      {/* Audio level bar */}
      {listening && (
        <div className="mt-3 h-1 bg-gray-700 rounded-full overflow-hidden">
          <div
            className={`h-full transition-all duration-75 ${isRecording ? 'bg-green-500' : 'bg-blue-500'}`}
            style={{ width: `${Math.min(100, audioLevel)}%` }}
          />
        </div>
      )}

      {/* Error Display */}
      {error && (
        <div className="mt-4 px-3 py-2 bg-red-500/10 border border-red-500/30 rounded-lg">
          <p className="text-xs text-red-400 text-center">{error}</p>
        </div>
      )}

      {/* Instructions */}
      <div className="mt-6 pt-4 border-t border-gray-700/50">
        <p className="text-xs text-gray-500 text-center">
          {isSupported
            ? listening
              ? 'Speak naturally - voice is detected automatically'
              : 'Click the microphone to enable voice detection'
            : 'Voice input not supported in this browser'
          }
        </p>
      </div>
    </div>
  );
}

export default VoiceControls;
