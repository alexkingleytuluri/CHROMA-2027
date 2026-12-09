import React, { useState } from 'react';
import {
  CalendarDays,
  MapPin,
  ExternalLink,
  Lock,
} from 'lucide-react';
import ChatWidget from './components/ChatWidget';
import EmergencyBar from './components/EmergencyBar';
import FacultyPanel from './components/FacultyPanel';

export default function App() {
  const [simulateOutage, setSimulateOutage] = useState(false);
  const [chatOpen, setChatOpen] = useState(false);
  const [facultyOpen, setFacultyOpen] = useState(false);
  const [sessionTraces, setSessionTraces] = useState([]);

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
      <main className="flex-1 max-w-5xl w-full mx-auto px-4 py-10 text-center">
        <h2 className="text-3xl font-extrabold text-slate-900">CHROMA chat widget demo</h2>
        <p className="mt-3 text-sm text-slate-600">Open the chat button in the bottom-right corner.</p>
      </main>

      {/* Stays mounted so the conversation survives closing the window */}
      <div className={`${chatOpen ? 'flex' : 'hidden'} fixed z-50 inset-0 sm:inset-auto sm:right-5 sm:bottom-5 sm:w-[400px] sm:h-[min(640px,calc(100vh-40px))] flex-col`}>
        <ChatWidget simulateOutage={simulateOutage} onNewTrace={handleNewTrace} onClose={() => setChatOpen(false)} />
      </div>
      {!chatOpen && (
        <button type="button" onClick={() => setChatOpen(true)} className="fixed z-50 right-5 bottom-5 rounded-full px-5 py-4 text-sm font-bold text-white shadow-xl bg-gradient-to-r from-indigo-700 via-purple-700 to-fuchsia-600">
          Ask CHROMA
        </button>
      )}

      <footer className="border-t border-slate-200 bg-white py-3 px-4 text-center text-[11px] text-slate-500">
        CHROMA 2027 Prototype · Intelligent Digital Companion for COLOURS 2027 (Aditya University)
      </footer>
    </div>
  );
}