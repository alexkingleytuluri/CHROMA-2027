import React, { useState, useRef, useEffect } from 'react';
import {
  Send,
  Sparkles,
  Calendar,
  Store,
  HelpCircle,
  Compass,
  Clock,
  CalendarCheck,
  RotateCcw,
} from 'lucide-react';
import { sendChatMessage } from '../api/client';
import { usePlan } from '../plan';
import ResultCards from './ResultCards';
import MyPlan from './MyPlan';

const QUICK_REPLIES = [
  { label: 'Plan My Fest', prompt: 'Plan my fest', icon: Sparkles },
  { label: 'Sports & Games', prompt: 'What sports events are available?', icon: Compass },
  { label: 'Culturals', prompt: 'Show me Culturals events', icon: Sparkles },
  { label: 'Creo Events', prompt: 'Show me Creo events', icon: HelpCircle },
  { label: 'Event Schedule', prompt: 'Show me events scheduled on January 8.', icon: Calendar },
  { label: 'Clash Check', prompt: 'Do Spot Photography and Running overlap on Day 1?', icon: Clock },
  { label: 'Biryani Stalls', prompt: 'Which stalls sell biryani?', icon: Store },
];

const WELCOME = [
  {
    id: 'welcome',
    role: 'assistant',
      answer:
        "Hi! I'm CHROMA, your guide to COLOURS 2027 (January 7–9). Ask about events, fees, venues, stalls or coordinators. Timings and stalls are sample data for now.",
      card_type: 'none',
      cards: [],
      sources: [],
      is_verified_answer: true,
      is_fallback: false,
  },
];

// Suggested next questions shown under the latest answer
function followUps(msg) {
  const n = msg.cards?.length || 0;
  switch (msg.card_type) {
    case 'event':
      return n === 1
        ? ['When is it?', 'Where is it?', 'Plan my fest']
        : ['Plan my fest', 'Which stalls sell biryani?', 'Show Creo events'];
    case 'schedule':
    case 'registration':
    case 'venue':
      return ['Plan my fest', 'Which stalls sell biryani?'];
    case 'clash':
      return ['Plan my fest', 'Show me events scheduled on January 8.'];
    case 'stall':
      return ['Which stalls sell ice cream?', 'Cool drinks', 'Plan my fest'];
    case 'plan':
      return ['Where is the first event?', 'Show emergency and coordinator contacts'];
    default:
      return [];
  }
}

export default function ChatWidget({ simulateOutage, onNewTrace, onClose, externalPrompt }) {
  const [messages, setMessages] = useState(WELCOME);
  const [showPlan, setShowPlan] = useState(false);
  const plan = usePlan();
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const lastRef = useRef(null);
  const busyRef = useRef(false);
  const contextRef = useRef(null);

  // Show the start of the newest message, so long answers are read from the top
  useEffect(() => {
    lastRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }, [messages]);

  // A question sent from outside the widget (e.g. tapping an arena tile on the page)
  const handledPrompt = useRef(null);
  useEffect(() => {
    if (externalPrompt && handledPrompt.current !== externalPrompt.id) {
      handledPrompt.current = externalPrompt.id;
      handleSend(externalPrompt.text);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [externalPrompt]);

  const resetChat = () => {
    if (busyRef.current) return;
    setMessages(WELCOME);
    contextRef.current = null;
    setInput('');
  };

  const handleSend = async (textToSend) => {
    const trimmed = (textToSend || '').trim();
    if (!trimmed || busyRef.current) return;
    busyRef.current = true;

    const userMsg = {
      id: `u-${Date.now()}`,
      role: 'user',
      answer: trimmed,
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    const response = await sendChatMessage(
      trimmed,
      simulateOutage,
      contextRef.current,
      messages.slice(1).slice(-6).map((m) => ({ role: m.role, text: m.answer })),
    );
    contextRef.current = response.context_event || contextRef.current;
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
    busyRef.current = false;
    setLoading(false);
  };

  return (
    <div className="relative bg-white sm:border border-slate-200 sm:rounded-2xl shadow-2xl overflow-hidden flex flex-col h-full">
      {showPlan && <MyPlan onClose={() => setShowPlan(false)} />}
      <div className="bg-gradient-to-r from-indigo-700 via-purple-700 to-fuchsia-600 px-4 py-3.5 text-white flex items-center justify-between gap-2">
        <div className="min-w-0">
          <h2 className="font-bold text-base leading-tight">CHROMA 2027</h2>
          <p className="text-[11px] text-indigo-100 truncate">Read-only guide</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setShowPlan(true)}
            aria-label="Open My Plan"
            title="My Plan"
            className="relative p-1.5 rounded-lg bg-white/15 hover:bg-white/25"
          >
            <CalendarCheck className="w-4 h-4" />
            {plan.length > 0 && (
              <span className="absolute -top-1.5 -right-1.5 min-w-[16px] h-4 px-1 rounded-full bg-amber-400 text-[10px] font-bold text-slate-900 flex items-center justify-center">
                {plan.length}
              </span>
            )}
          </button>
          <button type="button" onClick={resetChat} aria-label="Start a new chat" title="New chat" className="p-1.5 rounded-lg bg-white/15 hover:bg-white/25">
            <RotateCcw className="w-4 h-4" />
          </button>
          <button type="button" onClick={() => handleSend('Show emergency and coordinator contacts')} className="text-xs font-semibold bg-rose-600 px-3 py-1.5 rounded-full whitespace-nowrap">
            Help Desk
          </button>
          <button type="button" onClick={onClose} aria-label="Close chat" className="text-xl leading-none px-2">×</button>
        </div>
      </div>

      <div className="bg-slate-50 border-b border-slate-200 px-4 py-3">
        <div className="flex flex-nowrap gap-2 overflow-x-auto [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
          {QUICK_REPLIES.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.label}
                type="button"
                disabled={loading}
                onClick={() => handleSend(item.prompt)}
                className="shrink-0 whitespace-nowrap inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium bg-white border border-slate-300 text-slate-700 hover:border-indigo-500 hover:text-indigo-700 hover:bg-indigo-50/50 transition disabled:opacity-50"
              >
                <Icon className="w-3.5 h-3.5 text-indigo-600" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </div>
      </div>

      <div className="p-4 sm:p-5 space-y-4 flex-1 min-h-0 overflow-y-auto bg-slate-50/40">
        {messages.map((msg, index) => {
          const isUser = msg.role === 'user';
          return (
            <div key={msg.id} ref={index === messages.length - 1 ? lastRef : null} className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
              <div
                className={`max-w-[90%] sm:max-w-[82%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                  isUser
                    ? 'bg-indigo-600 text-white rounded-br-sm shadow-sm'
                    : 'bg-white border border-slate-200 text-slate-800 rounded-bl-sm shadow-sm'
                }`}
              >
                <div className="whitespace-pre-line">{msg.answer}</div>

                {!isUser && msg.card_type !== 'faq' && <ResultCards cardType={msg.card_type} cards={msg.cards} />}

                {!isUser && !loading && index === messages.length - 1 && index > 0 && followUps(msg).length > 0 && (
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {followUps(msg).map((q) => (
                      <button
                        key={q}
                        type="button"
                        onClick={() => handleSend(q)}
                        className="px-2.5 py-1 rounded-full text-[11px] font-medium bg-indigo-50 text-indigo-700 border border-indigo-200 hover:bg-indigo-100"
                      >
                        {q}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </div>
          );
        })}

        {loading && (
          <div className="flex justify-start">
            <div className="bg-white border border-slate-200 rounded-2xl px-4 py-3 text-xs text-slate-500 shadow-sm">
              Typing...
            </div>
          </div>
        )}
      </div>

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
          placeholder="Ask about COLOURS 2027..."
          className="flex-1 min-w-0 rounded-xl border border-slate-300 px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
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