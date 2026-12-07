import React, { useState, useRef, useEffect } from 'react';
import {
  Send,
  Sparkles,
  Calendar,
  MapPin,
  Store,
  ClipboardCheck,
  HelpCircle,
  ShieldAlert,
  Compass,
  Clock,
} from 'lucide-react';
import { sendChatMessage } from '../api/client';
import ResultCards from './ResultCards';

const QUICK_REPLIES = [
  { label: 'Find Events', prompt: 'What sports events are available?', icon: Compass },
  { label: 'Event Schedule', prompt: 'Show me events scheduled on January 8.', icon: Calendar },
  { label: 'Clash Check', prompt: 'Do Spot Photography and 200m Running overlap on Day 1?', icon: Clock },
  { label: 'Find Venues', prompt: 'Where is the dance competition happening?', icon: MapPin },
  { label: 'Find Stalls', prompt: 'Which stalls have food items?', icon: Store },
  { label: 'Registration Help', prompt: 'How do I register for the singing competition?', icon: ClipboardCheck },
  { label: 'FAQs', prompt: 'What are the rules for this event?', icon: HelpCircle },
];

export default function ChatWidget({ simulateOutage, onOpenEmergency, onNewTrace }) {
  const [messages, setMessages] = useState([
    {
      id: 'welcome',
      role: 'assistant',
      answer:
        "Hello! I'm CHROMA 2027, your intelligent digital companion for COLOURS 2027 (January 7–9, 2027 at Aditya University).\n\nI provide read-only, verified information on events, schedules, campus venues, food/activity stalls, and official registration links. Tap a quick action below or ask a question!",
      card_type: 'none',
      cards: [],
      sources: [],
      is_verified_answer: true,
      is_fallback: false,
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const handleSend = async (textToSend) => {
    const trimmed = (textToSend || '').trim();
    if (!trimmed || loading) return;

    const userMsg = {
      id: `u-${Date.now()}`,
      role: 'user',
      answer: trimmed,
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    const response = await sendChatMessage(trimmed, simulateOutage);
    const botMsg = {
      id: `b-${Date.now()}`,
      role: 'assistant',
      ...response,
    };
    setMessages((prev) => [...prev, botMsg]);
    if (onNewTrace && response.trace) {
      onNewTrace({
        query: trimmed,
        latency_ms: response.latency_ms,
        trace: response.trace,
      });
    }
    setLoading(false);
  };

  return (
    <div className="bg-white border border-slate-200 rounded-2xl shadow-lg overflow-hidden flex flex-col">
      {/* Chat Header */}
      <div className="bg-gradient-to-r from-indigo-700 via-purple-700 to-fuchsia-600 px-5 py-4 text-white flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-xl bg-white/15 backdrop-blur flex items-center justify-center">
            <Sparkles className="w-5 h-5 text-amber-300" />
          </div>
          <div>
            <h2 className="font-bold text-base leading-tight">CHROMA 2027 Assistant</h2>
            <p className="text-xs text-indigo-100">Read-Only Festival Companion · Zero PII · Verified Data</p>
          </div>
        </div>
        <span className="text-[11px] font-semibold bg-white/15 px-3 py-1 rounded-full">
          {simulateOutage ? '⚠️ Outage Simulation ON' : '● Connected to Verified Store'}
        </span>
      </div>

      {/* Quick Reply Chips */}
      <div className="bg-slate-50 border-b border-slate-200 px-4 py-3">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-2">
          Quick Festival Actions & Demo Scenarios
        </div>
        <div className="flex flex-wrap gap-2">
          {QUICK_REPLIES.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.label}
                type="button"
                disabled={loading}
                onClick={() => handleSend(item.prompt)}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium bg-white border border-slate-300 text-slate-700 hover:border-indigo-500 hover:text-indigo-700 hover:bg-indigo-50/50 transition disabled:opacity-50"
              >
                <Icon className="w-3.5 h-3.5 text-indigo-600" />
                <span>{item.label}</span>
              </button>
            );
          })}
          <button
            type="button"
            onClick={() => {
              onOpenEmergency();
              handleSend('Emergency and help desk contacts');
            }}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-semibold bg-rose-50 border border-rose-300 text-rose-700 hover:bg-rose-100 transition"
          >
            <ShieldAlert className="w-3.5 h-3.5 text-rose-600" />
            <span>Emergency / Help Desk</span>
          </button>
        </div>
      </div>

      {/* Message Stream */}
      <div className="p-4 sm:p-5 space-y-4 h-[460px] overflow-y-auto bg-slate-50/40">
        {messages.map((msg) => {
          const isUser = msg.role === 'user';
          return (
            <div key={msg.id} className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
              <div
                className={`max-w-[90%] sm:max-w-[82%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                  isUser
                    ? 'bg-indigo-600 text-white rounded-br-sm shadow-sm'
                    : 'bg-white border border-slate-200 text-slate-800 rounded-bl-sm shadow-sm'
                }`}
              >
                <div className="whitespace-pre-line">{msg.answer}</div>

                {!isUser && <ResultCards cardType={msg.card_type} cards={msg.cards} />}

                {!isUser && msg.sources && msg.sources.length > 0 && (
                  <div className="mt-2.5 pt-2 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
                    <span>Source: {msg.sources.join(' · ')}</span>
                    {msg.tool_used && (
                      <span className="font-mono bg-slate-100 text-slate-600 px-2 py-0.5 rounded">
                        {msg.tool_used}
                      </span>
                    )}
                  </div>
                )}
              </div>
            </div>
          );
        })}

        {loading && (
          <div className="flex justify-start">
            <div className="bg-white border border-slate-200 rounded-2xl px-4 py-3 text-xs text-slate-500 shadow-sm">
              Retrieving verified COLOURS 2027 records...
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input Form */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSend(input);
        }}
        className="border-t border-slate-200 bg-white p-3 sm:p-4 flex items-center gap-2"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about COLOURS 2027 events, Day 1 clashes, venues, stalls, or registration..."
          className="flex-1 rounded-xl border border-slate-300 px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-sm font-semibold bg-indigo-600 text-white hover:bg-indigo-700 transition disabled:opacity-50"
        >
          <span>Send</span>
          <Send className="w-4 h-4" />
        </button>
      </form>
    </div>
  );
}