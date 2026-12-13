import React, { useEffect, useState } from 'react';
import {
  CalendarDays,
  MapPin,
  ExternalLink,
  Lock,
  Theater,
  Trophy,
  Lightbulb,
  UtensilsCrossed,
  Sparkles,
  CalendarCheck,
  ShieldCheck,
} from 'lucide-react';
import { fetchDatabaseSummary } from './api/client';
import RobotLauncher from './components/RobotLauncher';
import ChatWidget from './components/ChatWidget';
import EmergencyBar from './components/EmergencyBar';
import FacultyPanel from './components/FacultyPanel';

export default function App() {
  const [simulateOutage, setSimulateOutage] = useState(false);
  const [chatOpen, setChatOpen] = useState(false);
  const [facultyOpen, setFacultyOpen] = useState(false);
  const [sessionTraces, setSessionTraces] = useState([]);
  const [externalPrompt, setExternalPrompt] = useState(null);
  const [counts, setCounts] = useState(null);

  useEffect(() => {
    fetchDatabaseSummary().then(setCounts);
  }, []);

  const askChroma = (text) => {
    setChatOpen(true);
    setExternalPrompt({ text, id: Date.now() });
  };

  const handleNewTrace = (traceItem) => {
    setSessionTraces((prev) => [traceItem, ...prev.slice(0, 19)]);
  };

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 text-slate-900">
      {/* Permanent Deterministic Emergency & Arena Coordinators Bar */}
      <EmergencyBar />

      {/* Authenticated Faculty & Dean Diagnostics Panel */}
      <FacultyPanel
        isOpen={facultyOpen}
        onClose={() => setFacultyOpen(false)}
        sessionTraces={sessionTraces}
      />

      {/* Main Header */}
      <header className="bg-white border-b border-slate-200 px-4 py-4">
        <div className="max-w-5xl mx-auto flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2.5">
              <h1 className="text-xl sm:text-2xl font-extrabold tracking-tight bg-gradient-to-r from-indigo-700 via-purple-700 to-fuchsia-600 bg-clip-text text-transparent">
                COLOURS 2027
              </h1>
              <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-amber-100 text-amber-900 border border-amber-200">
                Demo page · not the official website
              </span>
            </div>
            <div className="flex flex-wrap items-center gap-4 text-xs text-slate-600 mt-1">
              <span className="inline-flex items-center gap-1">
                <CalendarDays className="w-3.5 h-3.5 text-indigo-600" />
                January 7–9, 2027
              </span>
              <span className="inline-flex items-center gap-1">
                <MapPin className="w-3.5 h-3.5 text-rose-500" />
                Aditya University, Surampalem
              </span>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setFacultyOpen((prev) => !prev)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-slate-100 text-slate-800 border border-slate-300 hover:bg-slate-200 transition"
            >
              <Lock className="w-3.5 h-3.5 text-indigo-600" />
              <span>Faculty &amp; Dean</span>
            </button>

            <button
              type="button"
              onClick={() => setSimulateOutage((prev) => !prev)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
                simulateOutage
                  ? 'bg-amber-500 text-white border-amber-600'
                  : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-100'
              }`}
              title="Simulate AI outage to verify static fallback cards"
            >
              {simulateOutage ? 'Outage Mode: ON' : 'Test AI Fallback'}
            </button>

            <a
              href="https://colours.adityauniversity.in/"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-slate-900 text-white hover:bg-slate-800 transition"
            >
              <span>Official Portal</span>
              <ExternalLink className="w-3.5 h-3.5" />
            </a>
          </div>
        </div>
      </header>

      {/* Placeholder host page: the chat floats over it the way it would on the festival site */}
      <main className="flex-1 w-full">
        <section className="bg-gradient-to-br from-indigo-700 via-purple-700 to-fuchsia-600 text-white">
          <div className="max-w-5xl mx-auto px-4 py-12 sm:py-16 text-center">
            <p className="text-xs font-semibold tracking-widest uppercase text-indigo-100">Aditya University · Surampalem</p>
            <h2 className="mt-3 text-3xl sm:text-5xl font-extrabold leading-tight">Your guide to COLOURS 2027</h2>
            <p className="mt-3 max-w-2xl mx-auto text-sm sm:text-base text-indigo-100">
              Ask CHROMA about events, fees, venues, stalls and schedules, check for clashes, and build your own festival plan in seconds.
            </p>
            <div className="mt-6 flex flex-wrap justify-center gap-3">
              <button type="button" onClick={() => setChatOpen(true)} className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-white text-indigo-700 text-sm font-bold shadow-lg hover:bg-indigo-50">
                <Sparkles className="w-4 h-4" /> Chat with CHROMA
              </button>
              <button type="button" onClick={() => askChroma('Plan my fest')} className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-white/15 border border-white/40 text-sm font-bold hover:bg-white/25">
                <CalendarCheck className="w-4 h-4" /> Plan my fest
              </button>
            </div>
            <div className="mt-8 grid grid-cols-3 gap-3 max-w-xl mx-auto">
              {[
                [counts?.events ?? 32, 'events'],
                [counts?.stalls ?? 150, 'stalls'],
                [3, 'days'],
              ].map(([n, label]) => (
                <div key={label} className="rounded-2xl bg-white/10 border border-white/20 py-3">
                  <div className="text-2xl sm:text-3xl font-extrabold">{n}</div>
                  <div className="text-[11px] uppercase tracking-wide text-indigo-100">{label}</div>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="max-w-5xl mx-auto px-4 py-10">
          <h3 className="text-lg font-bold text-slate-900 text-center">Pick an arena to explore</h3>
          <div className="mt-5 grid grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              [Theater, 'Culturals', 'Dance, music, drama and more', 'Show me Culturals events', 'text-fuchsia-700 bg-fuchsia-100'],
              [Trophy, 'Sports & Games', 'Kabaddi, chess, running and more', 'What sports events are available?', 'text-emerald-700 bg-emerald-100'],
              [Lightbulb, 'Creo', 'Creative and technical contests', 'Show me Creo events', 'text-amber-700 bg-amber-100'],
              [UtensilsCrossed, 'Fete', 'Food stalls, fun games, DJ and more', 'What is there at the Fete?', 'text-sky-700 bg-sky-100'],
            ].map(([Icon, title, blurb, prompt, tone]) => (
              <button
                key={title}
                type="button"
                onClick={() => askChroma(prompt)}
                className="text-left rounded-2xl bg-white border border-slate-200 p-4 shadow-sm hover:shadow-md hover:-translate-y-0.5 transition"
              >
                <span className={`inline-flex w-10 h-10 rounded-xl items-center justify-center ${tone}`}>
                  <Icon className="w-5 h-5" />
                </span>
                <div className="mt-3 font-bold text-slate-900">{title}</div>
                <div className="mt-0.5 text-xs text-slate-600">{blurb}</div>
              </button>
            ))}
          </div>

          <div className="mt-8 flex flex-wrap justify-center gap-x-6 gap-y-2 text-xs text-slate-600">
            <span className="inline-flex items-center gap-1.5"><ShieldCheck className="w-4 h-4 text-emerald-600" /> Answers come from organizer-confirmed data</span>
            <span className="inline-flex items-center gap-1.5"><ShieldCheck className="w-4 h-4 text-emerald-600" /> Read-only: no registrations or payments</span>
            <span className="inline-flex items-center gap-1.5"><ShieldCheck className="w-4 h-4 text-emerald-600" /> Help Desk always one tap away</span>
          </div>
        </section>
      </main>

      {/* Stays mounted so the conversation survives closing the window */}
      <div className={`${chatOpen ? 'flex' : 'hidden'} fixed z-50 inset-0 sm:inset-auto sm:right-5 sm:bottom-5 sm:w-[400px] sm:h-[min(640px,calc(100vh-40px))] flex-col`}>
        <ChatWidget externalPrompt={externalPrompt} simulateOutage={simulateOutage} onNewTrace={handleNewTrace} onClose={() => setChatOpen(false)} />
      </div>
      {!chatOpen && <RobotLauncher onOpen={() => setChatOpen(true)} />}
    </div>
  );
}