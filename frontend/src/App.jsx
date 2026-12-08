import React, { useState, useEffect } from 'react';
import {
  CalendarDays,
  MapPin,
  ShieldCheck,
  ExternalLink,
  AlertOctagon,
  Lock,
} from 'lucide-react';
import ChatWidget from './components/ChatWidget';
import EmergencyDrawer from './components/EmergencyDrawer';
import FacultyDiagnosticsModal from './components/FacultyDiagnosticsModal';
import { fetchEmergencyContacts } from './api/client';

export default function App() {
  const [simulateOutage, setSimulateOutage] = useState(false);
  const [emergencyOpen, setEmergencyOpen] = useState(false);
  const [facultyOpen, setFacultyOpen] = useState(false);
  const [contacts, setContacts] = useState([]);
  const [latestTrace, setLatestTrace] = useState(null);

  useEffect(() => {
    fetchEmergencyContacts().then(setContacts);
  }, []);

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 text-slate-900">
      {/* Permanent Deterministic Emergency & Help Desk Banner */}
      <div className="bg-rose-50 border-b border-rose-200 px-4 py-2">
        <div className="max-w-5xl mx-auto flex flex-wrap items-center justify-between gap-2 text-xs">
          <div className="flex items-center gap-2 font-semibold text-rose-900">
            <AlertOctagon className="w-4 h-4 text-rose-600 shrink-0" />
            <span>Emergency, Medical &amp; Arena Faculty Coordinators (Verified Directory)</span>
          </div>
          <button
            type="button"
            onClick={() => setEmergencyOpen((prev) => !prev)}
            className="px-3 py-1 rounded-full font-semibold bg-rose-600 text-white hover:bg-rose-700 transition"
          >
            {emergencyOpen ? 'Hide Contacts' : 'View Coordinators & Help Desk'}
          </button>
        </div>
      </div>

      {/* Main Header */}
      <header className="bg-white border-b border-slate-200 px-4 py-4">
        <div className="max-w-5xl mx-auto flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2.5">
              <h1 className="text-xl sm:text-2xl font-extrabold tracking-tight bg-gradient-to-r from-indigo-700 via-purple-700 to-fuchsia-600 bg-clip-text text-transparent">
                COLOURS 2027
              </h1>
              <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-amber-100 text-amber-900 border border-amber-200">
                32 Official Events Synced · colours.adityauniversity.in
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
              onClick={() => setFacultyOpen(true)}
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

      {/* Main Content */}
      <main className="flex-1 max-w-5xl w-full mx-auto px-4 py-6 space-y-5">
        {emergencyOpen && (
          <EmergencyDrawer contacts={contacts} onClose={() => setEmergencyOpen(false)} />
        )}

        <div className="bg-indigo-50/70 border border-indigo-100 rounded-xl px-4 py-3 flex flex-wrap items-center justify-between gap-3 text-xs text-indigo-950">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-indigo-600 shrink-0" />
            <span>
              <strong>Governance Policy:</strong> Read-only festival guide. CHROMA never collects student personal data, submits registrations, or processes payments.
            </span>
          </div>
          <span className="text-[11px] font-medium text-indigo-700">
            Categories: Culturals · Sports · Creo · Fete
          </span>
        </div>

        <ChatWidget
          simulateOutage={simulateOutage}
          onOpenEmergency={() => setEmergencyOpen(true)}
          onNewTrace={setLatestTrace}
        />
      </main>

      <footer className="border-t border-slate-200 bg-white py-3 px-4 text-center text-[11px] text-slate-500">
        CHROMA 2027 Prototype · Intelligent Digital Companion for COLOURS 2027 (Aditya University)
      </footer>

      <FacultyDiagnosticsModal
        isOpen={facultyOpen}
        onClose={() => setFacultyOpen(false)}
        latestTrace={latestTrace}
      />
    </div>
  );
}