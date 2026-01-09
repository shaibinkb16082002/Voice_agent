/**
 * Custom hook for continuous voice recording using Web Speech API
 *
 * Uses browser's built-in speech recognition in continuous mode
 * Automatically detects speech and transcribes without push-to-talk
 */
import { useState, useCallback, useRef, useEffect } from 'react';

export function useVoiceRecorder(onTranscript) {
  const [isListening, setIsListening] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [audioLevel, setAudioLevel] = useState(0);
  const [error, setError] = useState(null);
  const [isSpeechActive, setIsSpeechActive] = useState(false);
  const [isSupported, setIsSupported] = useState(true);
  const [interimTranscript, setInterimTranscript] = useState('');

  const recognitionRef = useRef(null);
  const audioContextRef = useRef(null);
  const analyserRef = useRef(null);
  const streamRef = useRef(null);
  const animationFrameRef = useRef(null);
  const shouldRestartRef = useRef(false);

  // Check browser support
  useEffect(() => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setIsSupported(false);
      setError('Speech recognition not supported. Try Chrome or Edge.');
    }
  }, []);

  // Audio level monitoring for visual feedback
  const monitorAudioLevel = useCallback(() => {
    if (!analyserRef.current) return;

    const dataArray = new Uint8Array(analyserRef.current.frequencyBinCount);
    analyserRef.current.getByteFrequencyData(dataArray);

    const average = dataArray.reduce((a, b) => a + b, 0) / dataArray.length;
    setAudioLevel(Math.min(100, average * 1.5));

    if (isListening) {
      animationFrameRef.current = requestAnimationFrame(monitorAudioLevel);
    }
  }, [isListening]);

  // Setup audio context for visualization
  const setupAudioContext = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true }
      });
      streamRef.current = stream;

      audioContextRef.current = new (window.AudioContext || window.webkitAudioContext)();
      analyserRef.current = audioContextRef.current.createAnalyser();
      const source = audioContextRef.current.createMediaStreamSource(stream);
      source.connect(analyserRef.current);
      analyserRef.current.fftSize = 256;

      monitorAudioLevel();
    } catch (err) {
      console.error('Audio context setup error:', err);
    }
  }, [monitorAudioLevel]);

  // Cleanup audio resources
  const cleanupAudio = useCallback(() => {
    if (animationFrameRef.current) {
      cancelAnimationFrame(animationFrameRef.current);
    }
    if (audioContextRef.current && audioContextRef.current.state !== 'closed') {
      audioContextRef.current.close();
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
    }
    setAudioLevel(0);
  }, []);

  // Start continuous listening
  const startListening = useCallback(async () => {
    if (!isSupported) return;

    try {
      setError(null);
      shouldRestartRef.current = true;

      // Setup audio visualization
      await setupAudioContext();

      // Setup speech recognition
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      const recognition = new SpeechRecognition();
      recognitionRef.current = recognition;

      // Configure for continuous listening
      recognition.continuous = true;
      recognition.interimResults = true;
      recognition.lang = 'en-US';
      recognition.maxAlternatives = 1;

      recognition.onstart = () => {
        console.log('[Speech] Recognition started');
        setIsListening(true);
      };

      recognition.onresult = (event) => {
        let interim = '';
        let final = '';

        for (let i = event.resultIndex; i < event.results.length; i++) {
          const transcript = event.results[i][0].transcript;
          if (event.results[i].isFinal) {
            final += transcript;
          } else {
            interim += transcript;
          }
        }

        // Show interim results
        if (interim) {
          setIsSpeechActive(true);
          setInterimTranscript(interim);
        }

        // Process final results
        if (final.trim()) {
          console.log('[Speech] Final transcript:', final);
          setIsSpeechActive(false);
          setInterimTranscript('');
          if (onTranscript) {
            onTranscript(final.trim());
          }
        }
      };

      recognition.onspeechstart = () => {
        console.log('[Speech] Speech detected');
        setIsSpeechActive(true);
      };

      recognition.onspeechend = () => {
        console.log('[Speech] Speech ended');
        setIsSpeechActive(false);
      };

      recognition.onerror = (event) => {
        console.error('[Speech] Error:', event.error);

        if (event.error === 'not-allowed') {
          setError('Microphone access denied');
          shouldRestartRef.current = false;
        } else if (event.error === 'no-speech') {
          // No speech detected - this is normal, will auto-restart
        } else if (event.error === 'network') {
          setError('Network error - check internet connection');
        } else if (event.error !== 'aborted') {
          setError(`Recognition error: ${event.error}`);
        }
      };

      recognition.onend = () => {
        console.log('[Speech] Recognition ended');
        setIsSpeechActive(false);

        // Auto-restart if still supposed to be listening
        if (shouldRestartRef.current && recognitionRef.current) {
          console.log('[Speech] Auto-restarting...');
          setTimeout(() => {
            try {
              recognitionRef.current?.start();
            } catch (e) {
              console.log('[Speech] Restart failed:', e.message);
            }
          }, 100);
        } else {
          setIsListening(false);
        }
      };

      recognition.start();
      console.log('[Speech] Started continuous listening');

    } catch (err) {
      console.error('[Speech] Start error:', err);
      setError(err.message || 'Failed to start listening');
      setIsListening(false);
      shouldRestartRef.current = false;
    }
  }, [isSupported, setupAudioContext, onTranscript]);

  // Stop listening
  const stopListening = useCallback(() => {
    console.log('[Speech] Stopping...');
    shouldRestartRef.current = false;

    if (recognitionRef.current) {
      recognitionRef.current.stop();
      recognitionRef.current = null;
    }

    setIsListening(false);
    setIsSpeechActive(false);
    setInterimTranscript('');
    cleanupAudio();
  }, [cleanupAudio]);

  // Toggle listening
  const toggleListening = useCallback(() => {
    if (isListening) {
      stopListening();
    } else {
      startListening();
    }
  }, [isListening, startListening, stopListening]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      shouldRestartRef.current = false;
      if (recognitionRef.current) {
        recognitionRef.current.stop();
      }
      cleanupAudio();
    };
  }, [cleanupAudio]);

  return {
    isListening,
    isRecording: isSpeechActive,
    isProcessing,
    audioLevel,
    error,
    isSupported,
    isLoading: false,
    isSpeechActive,
    interimTranscript,
    startListening,
    stopListening,
    toggleListening,
    // Backwards compatibility
    startRecording: startListening,
    stopRecording: stopListening,
    toggleRecording: toggleListening,
  };
}

export default useVoiceRecorder;
