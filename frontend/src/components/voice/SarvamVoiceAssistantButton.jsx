import React, { useState, useEffect, useRef } from 'react';
import { 
  Mic, 
  MicOff, 
  PhoneOff, 
  Sparkles, 
  Volume2, 
  Loader2, 
  AlertCircle, 
  X, 
  ChevronDown,
  RefreshCw
} from 'lucide-react';
import { SarvamSession } from '../../services/sarvamSession';

// Subtle Animated Audio Waveform Bars Component
function AudioWaveform({ isSpeaking = false, isListening = false }) {
  return (
    <div className="flex items-center gap-0.5 px-0.5">
      <span 
        className={`w-0.5 rounded-full transition-all duration-300 ${
          isSpeaking 
            ? 'h-3.5 bg-gold-400 animate-pulse' 
            : isListening 
            ? 'h-3 bg-emerald-400 animate-pulse' 
            : 'h-2 bg-emerald-400/70 group-hover:h-3'
        }`} 
        style={{ animationDuration: '0.6s', animationDelay: '0ms' }} 
      />
      <span 
        className={`w-0.5 rounded-full transition-all duration-300 ${
          isSpeaking 
            ? 'h-4.5 bg-gold-300 animate-pulse' 
            : isListening 
            ? 'h-4 bg-emerald-300 animate-pulse' 
            : 'h-3.5 bg-emerald-300/80 group-hover:h-4'
        }`} 
        style={{ animationDuration: '0.8s', animationDelay: '150ms' }} 
      />
      <span 
        className={`w-0.5 rounded-full transition-all duration-300 ${
          isSpeaking 
            ? 'h-2.5 bg-gold-400 animate-pulse' 
            : isListening 
            ? 'h-2.5 bg-emerald-400 animate-pulse' 
            : 'h-2 bg-emerald-400/70 group-hover:h-2.5'
        }`} 
        style={{ animationDuration: '0.7s', animationDelay: '300ms' }} 
      />
      <span 
        className={`w-0.5 rounded-full transition-all duration-300 ${
          isSpeaking 
            ? 'h-3.5 bg-gold-300 animate-pulse' 
            : isListening 
            ? 'h-3.5 bg-emerald-300 animate-pulse' 
            : 'h-3 bg-emerald-300/70 group-hover:h-3.5'
        }`} 
        style={{ animationDuration: '0.9s', animationDelay: '450ms' }} 
      />
    </div>
  );
}

export default function SarvamVoiceAssistantButton({
  orgId = "019e90ca-b3c9-79f3-9722-9b051c1e9794",
  workspaceId = "019e90ca-b3fb-7068-87b1-86581ef98843",
  appId = "GIS-Voice-A-13665fa2-61ad"
}) {
  // Session States: 'idle' | 'connecting' | 'listening' | 'speaking' | 'ending' | 'error'
  const [sessionState, setSessionState] = useState('idle');
  const [errorMessage, setErrorMessage] = useState(null);
  const [isMuted, setIsMuted] = useState(false);
  const [transcriptHistory, setTranscriptHistory] = useState([]);
  const [latestTranscript, setLatestTranscript] = useState('');
  const [showActiveCard, setShowActiveCard] = useState(false);
  const [audioLevel, setAudioLevel] = useState(0);
  const [isMobileExpanded, setIsMobileExpanded] = useState(false);

  const sessionRef = useRef(null);
  const transcriptEndRef = useRef(null);

  // Auto scroll transcript card
  useEffect(() => {
    if (transcriptEndRef.current) {
      transcriptEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [transcriptHistory, latestTranscript]);

  // Clean up session on unmount
  useEffect(() => {
    return () => {
      if (sessionRef.current) {
        sessionRef.current.stop();
        sessionRef.current = null;
      }
    };
  }, []);

  const handleStartSession = async () => {
    setErrorMessage(null);
    setTranscriptHistory([]);
    setLatestTranscript('');

    try {
      const apiKey = import.meta.env.VITE_SARVAM_EMBED_KEY;
      
      const session = new SarvamSession({
        apiKey: apiKey,
        orgId: orgId,
        workspaceId: workspaceId,
        appId: appId,
        userId: "demo_user",
        userIdentifierType: "custom",
        interactionType: 'call',
        agentVariables: {
          call_summary: "Prospective parent & student inquiry about Greenfield International School admissions, campus facilities, and academic curriculum",
          user_name: "Parent / Student"
        }
      });

      sessionRef.current = session;

      // Listen for state changes
      session.on('statechange', ({ state, error, message }) => {
        setSessionState(state);
        if (state === 'listening' || state === 'speaking') {
          setShowActiveCard(true);
        }
        if (state === 'error' && error) {
          setErrorMessage(error);
        }
        if (state === 'idle' || state === 'disconnected') {
          setShowActiveCard(false);
        }
      });

      // Listen for transcripts
      session.on('transcript', (msg) => {
        if (msg) {
          const text = msg.text || (typeof msg === 'string' ? msg : '');
          if (text) {
            setLatestTranscript(text);
            setTranscriptHistory((prev) => [
              ...prev.slice(-8), 
              { 
                text, 
                role: msg.role || 'assistant', 
                time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) 
              }
            ]);
          }
        }
      });

      // Listen for audio output levels
      session.on('level', (level) => {
        if (level && typeof level.peak === 'number') {
          setAudioLevel(Math.min(1, Math.max(0, level.peak)));
        }
      });

      // Start the voice session
      await session.start();

    } catch (err) {
      console.warn('[SarvamVoiceAssistant] Start error:', err);
      setSessionState('error');
      let msg = err.message || 'Unable to connect to the voice assistant.';
      if (msg.includes('Invalid API key format') || msg.includes('401')) {
        msg = 'Invalid Embed Key format: Please make sure you are using the Embed-Scoped Key from your Sarvam Dashboard (Agent > Embed tab).';
      } else if (msg.includes('WebSocket connection error') || msg.includes('403')) {
        msg = 'Agent Connection Refused (403): Please ensure your agent "GIS-Voice-A-13665fa2-61ad" is Published / Deployed in your Sarvam Dashboard.';
      }
      setErrorMessage(msg);
    }
  };

  const handleStopSession = async () => {
    if (sessionRef.current) {
      await sessionRef.current.stop();
      sessionRef.current = null;
    }
    setSessionState('idle');
    setShowActiveCard(false);
    setAudioLevel(0);
  };

  const handleToggleMute = () => {
    if (sessionRef.current && sessionRef.current.agent) {
      if (isMuted) {
        sessionRef.current.agent.unmute();
        setIsMuted(false);
      } else {
        sessionRef.current.agent.mute();
        setIsMuted(true);
      }
    }
  };

  const isSessionActive = sessionState === 'connecting' || sessionState === 'listening' || sessionState === 'speaking';

  // State display configuration
  const getButtonContent = () => {
    switch (sessionState) {
      case 'connecting':
        return {
          mainText: 'Connecting to Greenfield AI…',
          subText: 'Establishing Voice Channel',
        };
      case 'listening':
        return {
          mainText: 'Listening…',
          subText: 'Speak freely to Greenfield AI',
        };
      case 'speaking':
        return {
          mainText: 'Greenfield AI is speaking…',
          subText: 'Real-time Voice Concierge',
        };
      case 'error':
        return {
          mainText: 'Connection Notice',
          subText: 'Tap to retry connection',
        };
      default:
        return {
          mainText: 'Talk to Greenfield AI',
          subText: '24/7 Voice Assistant',
        };
    }
  };

  const buttonContent = getButtonContent();

  const handleMainButtonClick = () => {
    if (isSessionActive) {
      setShowActiveCard(!showActiveCard);
    } else {
      handleStartSession();
    }
  };

  return (
    <div className="fixed bottom-5 right-4 sm:bottom-6 sm:right-6 z-50 flex flex-col items-end pointer-events-auto select-none">
      
      {/* ── EXPANDED ACTIVE CALL / TRANSCRIPTION CARD ── */}
      {showActiveCard && isSessionActive && (
        <div className="mb-3 w-80 sm:w-96 bg-ivory border border-gold-500/30 rounded-2xl shadow-2xl overflow-hidden animate-in fade-in slide-in-from-bottom-3 duration-200">
          
          {/* Header */}
          <div className="bg-forest-950 text-ivory px-4 py-3 flex items-center justify-between border-b border-gold-400/30">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-full bg-forest-900 border border-gold-400/40 flex items-center justify-center text-gold-400 shadow-inner">
                <Mic className="w-4 h-4 text-gold-400 animate-pulse" />
              </div>
              <div>
                <h4 className="font-serif text-xs font-bold tracking-wide text-gold-200">
                  Greenfield AI Voice Concierge
                </h4>
                <div className="flex items-center gap-1.5 text-[10px] text-emerald-300 font-medium">
                  <span className={`w-1.5 h-1.5 rounded-full ${
                    sessionState === 'speaking' ? 'bg-amber-400 animate-ping' : 'bg-emerald-400 animate-pulse'
                  }`} />
                  <span>
                    {sessionState === 'speaking' ? 'Greenfield AI is speaking…' : isMuted ? 'Microphone Muted' : 'Listening… Speak freely'}
                  </span>
                </div>
              </div>
            </div>

            <button
              type="button"
              onClick={() => setShowActiveCard(false)}
              className="p-1.5 text-ivory/70 hover:text-ivory rounded-lg hover:bg-forest-900 transition-colors cursor-pointer"
              title="Minimize panel"
            >
              <ChevronDown className="w-4 h-4" />
            </button>
          </div>

          {/* Body: Live Conversation Subtitles */}
          <div className="p-3.5 bg-ivory max-h-52 overflow-y-auto space-y-2 text-xs">
            {transcriptHistory.length === 0 && !latestTranscript ? (
              <div className="py-5 text-center text-charcoal-700 space-y-1">
                <p className="font-serif font-bold text-forest-950 text-xs">Greenfield AI Voice Agent Ready</p>
                <p className="text-[11px] text-charcoal-600">
                  Ask about admissions 2026-27, campus architecture, fees, curriculum, and school hours.
                </p>
              </div>
            ) : (
              <div className="space-y-2">
                {transcriptHistory.map((item, idx) => (
                  <div 
                    key={idx} 
                    className={`p-2.5 rounded-xl text-xs leading-relaxed ${
                      item.role === 'user' 
                        ? 'bg-forest-950 text-ivory ml-6 rounded-tr-xs shadow-sm' 
                        : 'bg-white border border-gold-500/20 text-charcoal-900 mr-6 rounded-tl-xs shadow-sm font-serif'
                    }`}
                  >
                    <p className="font-medium">{item.text}</p>
                    <span className="text-[9px] opacity-60 block text-right mt-1 font-sans">{item.time}</span>
                  </div>
                ))}
                <div ref={transcriptEndRef} />
              </div>
            )}
          </div>

          {/* Controls Bar */}
          <div className="p-2.5 bg-forest-900/10 border-t border-forest-800/10 flex items-center justify-between gap-2">
            <button
              type="button"
              onClick={handleToggleMute}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-all cursor-pointer border ${
                isMuted 
                  ? 'bg-amber-50 text-amber-900 border-amber-300 font-bold' 
                  : 'bg-white text-forest-950 hover:bg-forest-50 border-gold-500/30'
              }`}
              title={isMuted ? 'Unmute microphone' : 'Mute microphone'}
            >
              {isMuted ? <MicOff className="w-3.5 h-3.5 text-amber-700" /> : <Mic className="w-3.5 h-3.5 text-forest-900" />}
              <span>{isMuted ? 'Muted' : 'Mute Mic'}</span>
            </button>

            <button
              type="button"
              onClick={handleStopSession}
              className="px-3.5 py-1.5 rounded-lg bg-rose-700 hover:bg-rose-800 text-white text-xs font-bold flex items-center gap-1.5 shadow-sm transition-colors cursor-pointer"
            >
              <PhoneOff className="w-3.5 h-3.5" />
              <span>End Call</span>
            </button>
          </div>

        </div>
      )}

      {/* ── ERROR POPUP BANNER ── */}
      {sessionState === 'error' && errorMessage && (
        <div className="mb-3 max-w-xs sm:max-w-sm bg-ivory border border-rose-300 rounded-2xl p-3.5 shadow-xl text-xs animate-in fade-in duration-200">
          <div className="flex items-start gap-2.5">
            <AlertCircle className="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />
            <div className="flex-1 min-w-0">
              <h5 className="font-bold text-rose-950 text-xs">AI Voice Assistant Notice</h5>
              <p className="text-charcoal-700 mt-0.5 leading-relaxed text-[11px]">
                {errorMessage}
              </p>
              
              <div className="mt-2 flex items-center gap-2">
                <button
                  type="button"
                  onClick={handleStartSession}
                  className="px-2.5 py-1 rounded-md bg-rose-100 hover:bg-rose-200 text-rose-900 font-bold text-[10.5px] border border-rose-300 flex items-center gap-1 cursor-pointer"
                >
                  <RefreshCw className="w-3 h-3" />
                  Try Again
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setSessionState('idle');
                    setErrorMessage(null);
                  }}
                  className="text-charcoal-600 hover:text-charcoal-900 text-[10.5px] font-semibold cursor-pointer"
                >
                  Dismiss
                </button>
              </div>
            </div>

            <button
              type="button"
              onClick={() => {
                setSessionState('idle');
                setErrorMessage(null);
              }}
              className="p-1 text-charcoal-400 hover:text-charcoal-700"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      )}

      {/* ── REFINED COMPACT PILL-SHAPED AI VOICE CONCIERGE BUTTON ── */}
      <div className="relative group">
        
        {/* Subtle Ambient Green Pulse Halo Animation */}
        <div className={`absolute -inset-1 rounded-full bg-emerald-500/20 blur-md pointer-events-none transition-opacity duration-500 ${
          isSessionActive ? 'opacity-100 animate-pulse' : 'opacity-40 group-hover:opacity-80'
        }`} />

        {/* ── MOBILE COMPACT CIRCULAR BUTTON (Collapses on small screens unless expanded or active) ── */}
        <div className="sm:hidden">
          {!isMobileExpanded && !isSessionActive ? (
            <button
              type="button"
              onClick={() => {
                setIsMobileExpanded(true);
                handleStartSession();
              }}
              className="relative w-13 h-13 rounded-full bg-forest-950 border border-gold-400/50 shadow-2xl flex items-center justify-center text-ivory hover:border-gold-400 active:scale-95 transition-all cursor-pointer ring-1 ring-emerald-500/20"
              aria-label="Talk to Greenfield AI 24/7 Voice Assistant"
            >
              {/* Mic Icon */}
              <div className="w-8 h-8 rounded-full bg-forest-900 border border-gold-400/30 flex items-center justify-center text-gold-300">
                <Mic className="w-4 h-4 text-gold-300" />
              </div>

              {/* Small "AI" Indicator Badge */}
              <span className="absolute -top-1 -right-1 px-1.5 py-0.5 rounded-full bg-gold-400 text-forest-950 text-[9px] font-bold tracking-tight shadow-md border border-forest-950">
                AI
              </span>

              {/* Subtle Live Audio Waveform ring indicator */}
              <span className="absolute inset-0 rounded-full border border-emerald-400/30 animate-ping pointer-events-none opacity-40" />
            </button>
          ) : null}
        </div>

        {/* ── MAIN DESKTOP & EXPANDED MOBILE COMPACT PILL BUTTON ── */}
        <div className={`${!isMobileExpanded && !isSessionActive ? 'hidden sm:block' : 'block'}`}>
          <button
            type="button"
            onClick={handleMainButtonClick}
            className={`relative flex items-center gap-3 px-4 py-2.5 sm:px-4.5 sm:py-2.5 rounded-full backdrop-blur-md transition-all duration-300 shadow-2xl cursor-pointer border ${
              sessionState === 'connecting'
                ? 'bg-forest-950 text-gold-200 border-gold-400 ring-2 ring-gold-400/30 scale-[1.02]'
                : sessionState === 'speaking'
                ? 'bg-forest-950 text-gold-200 border-amber-400 ring-2 ring-amber-400/30 scale-[1.02]'
                : sessionState === 'listening'
                ? 'bg-forest-950 text-emerald-100 border-emerald-400 ring-2 ring-emerald-400/30 scale-[1.02]'
                : sessionState === 'error'
                ? 'bg-forest-950 text-rose-200 border-rose-400'
                : 'bg-forest-950/95 hover:bg-forest-950 text-ivory border-gold-400/45 hover:border-gold-400 hover:scale-[1.02] shadow-gold-500/10 ring-1 ring-emerald-500/20'
            }`}
            title="Talk to Greenfield AI · 24/7 Voice Assistant"
            aria-label="Talk to Greenfield AI · 24/7 Voice Assistant"
          >
            {/* Small Circular Microphone Icon Area with Audio Waveform */}
            <div className="relative flex items-center justify-center shrink-0">
              <div className={`w-8 h-8 rounded-full flex items-center justify-center transition-all ${
                sessionState === 'speaking'
                  ? 'bg-amber-400/20 text-amber-300 border border-amber-400/40'
                  : sessionState === 'listening'
                  ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-400/40'
                  : 'bg-forest-900 text-gold-300 border border-gold-400/35 group-hover:border-gold-400'
              }`}>
                {sessionState === 'connecting' ? (
                  <Loader2 className="w-4 h-4 animate-spin text-gold-400" />
                ) : sessionState === 'speaking' ? (
                  <Volume2 className="w-4 h-4 text-amber-300 animate-bounce" />
                ) : sessionState === 'listening' ? (
                  <Mic className="w-4 h-4 text-emerald-300 animate-pulse" />
                ) : sessionState === 'error' ? (
                  <AlertCircle className="w-4 h-4 text-rose-300" />
                ) : (
                  <Mic className="w-4 h-4 text-gold-300 group-hover:scale-110 transition-transform" />
                )}
              </div>

              {/* Active / Idle Beacon Dot */}
              <span className={`absolute -top-0.5 -right-0.5 w-2 h-2 rounded-full ring-2 ring-forest-950 ${
                sessionState === 'speaking' 
                  ? 'bg-amber-400 animate-ping' 
                  : sessionState === 'listening' 
                  ? 'bg-emerald-400 animate-pulse' 
                  : 'bg-emerald-400'
              }`} />
            </div>

            {/* Main & Secondary Text Area */}
            <div className="flex flex-col items-start text-left pr-1">
              <div className="flex items-center gap-1.5">
                <span className="font-serif font-bold text-xs sm:text-sm tracking-wide text-ivory leading-tight whitespace-nowrap">
                  {buttonContent.mainText}
                </span>
              </div>
              <span className="text-[10px] tracking-wide text-gold-300/90 font-medium leading-tight">
                {buttonContent.subText}
              </span>
            </div>

            {/* Subtle Animated Audio Waveform Visualizer */}
            <AudioWaveform 
              isSpeaking={sessionState === 'speaking'} 
              isListening={sessionState === 'listening'} 
            />

            {/* Mobile Close/Collapse button if expanded manually */}
            {isMobileExpanded && !isSessionActive && (
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  setIsMobileExpanded(false);
                }}
                className="sm:hidden p-1 text-ivory/50 hover:text-ivory ml-1"
                title="Collapse"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </button>
        </div>

      </div>

    </div>
  );
}

