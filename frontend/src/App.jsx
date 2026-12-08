import React, { useState } from 'react';
import { CalendarDays, MapPin, ShieldCheck, WifiOff, ExternalLink, Lock } from 'lucide-react';
import EmergencyBar from './components/EmergencyBar';
import ChatWidget from './components/ChatWidget';
import FacultyPanel from './components/FacultyPanel';

export default function App() {
  const [simulateOutage, setSimulateOutage] = useState(false);
  const [forceEmergencyOpen, setForceEmergencyOpen] = useState(false);
  const [facultyOpen, setFacultyOpen] = useState(false);
  const [sessionTraces, setSessionTraces] = useState([]);

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      {/* Authenticated Faculty & Dean Diagnostics Drawer */}
      <FacultyPanel
        isOpen={facultyOpen}
        onClose={() => setFacultyOpen(false)}
        sessionTraces={sessionTraces}
      />

      {/* Always-accessible Emergency & Help Desk bar (independent of AI chat) */}
      <EmergencyBar forceOpen={forceEmergencyOpen} />

      {/* Festival Top Navigation */}
      <header className="bg-white border-b border-slate-200">
        <div className="max-w-5xl mx-auto px-4 py-4 flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xl font-extrabold tracking-tight bg-gradient-to-r from-indigo-700 via-purple-600 to-amber-500 bg-clip-text text-transparent">
                COLOURS 2027
              </span>
              <span className="text-[11px] font-semibold bg-amber-100 text-amber-900 border border-amber-200 px-2.5 py-0.5 rounded-full">
                Prototype Â· Sample Demo Data
              </span>
            </div>
            <p className="text-xs text-slate-600 mt-0.5 flex flex-wrap items-center gap-3">
              <span className="inline-flex items-center gap-1">
                <CalendarDays className="w-3.5 h-3.5 text-indigo-600" />
                January 7â€“9, 2027
              </span>
              <span className="inline-flex items-center gap-1">
                <MapPin className="w-3.5 h-3.5 text-rose-500" />
                Aditya University, Surampalem
              </span>
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={() => setFacultyOpen((prev) => !prev)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-slate-100 text-slate-800 border border-slate-300 hover:bg-slate-200 transition"
              title="Authenticated Faculty & Dean Diagnostics"
            >
              <Lock className="w-3.5 h-3.5 text-indigo-600" />
              <span>Faculty & Dean</span>
            </button>

            <button
              type="button"
              onClick={() => setSimulateOutage((prev) => !prev)}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
                simulateOutage
                  ? 'bg-amber-600 text-white border-amber-600'
                  : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-100'
              }`}
              title="Test Demonstration Scenario 10: AI Service Failure Static Fallback"
            >
              <WifiOff className="w-3.5 h-3.5" />
              <span>{simulateOutage ? 'Outage Mode: ON' : 'Test AI Fallback'}</span>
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

      {/* Main Content */}
      <main className="flex-1 max-w-5xl w-full mx-auto px-4 py-6 space-y-5">
        <div className="bg-indigo-50/70 border border-indigo-100 rounded-xl px-4 py-3 flex flex-wrap items-center justify-between gap-2 text-xs text-indigo-950">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-indigo-600 shrink-0" />
            <span>
              <strong>Governance Policy:</strong> Read-only festival guide. CHROMA never collects student personal data, submits registrations, or processes payments.
            </span>
          </div>
          <span className="text-[11px] text-indigo-700 font-medium">
            Categories: Culturals Â· Sports Â· Creo Â· Fete
          </span>
        </div>

        <ChatWidget
          simulateOutage={simulateOutage}
          onOpenEmergency={() => setForceEmergencyOpen(true)}
          onNewTrace={(t) => setSessionTraces((prev) => [...prev, t])}
        />
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-200 bg-white py-3 px-4 text-center text-xs text-slate-500">
        CHROMA 2027 Prototype Â· Standalone Local Demonstration for COLOURS 2027 (Aditya University)
      </footer>
    </div>
  );
}
