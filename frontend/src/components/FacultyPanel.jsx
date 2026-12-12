import React, { useState, useEffect } from 'react';
import {
  Lock,
  Unlock,
  RefreshCw,
  BarChart3,
  Cpu,
  AlertCircle,
  CheckCircle2,
  X,
} from 'lucide-react';
import {
  verifyFacultyPin,
  fetchFacultyAnalytics,
  triggerFacultySheetSync,
} from '../api/client';

const SAMPLE_SHEET_UPDATE_CSV = `event_id,event_name,category,description,objectives,rules,eligibility,participation_type,team_size,status,last_updated,source,updated_by
EVT-99,Inter-University Basketball Cup,Sports,[SAMPLE DEMO DATA] 5v5 knockout collegiate basketball tournament added via Faculty Google Sheet.,Promote collegiate team sports.,Standard FIBA rules; college bonafide required.,Open to recognized college teams.,Team,5 to 10 members,Confirmed,2026-12-07 21:45,Google Sheet (Live Sync),Faculty Coordinator
EVT-100,Unconfirmed Midnight Concert,Culturals,Draft entry that should NOT appear publicly.,Pending approval.,Pending.,Pending.,Individual,1,Pending,2026-12-07 21:45,Google Sheet (Draft),Draft Organizer`;

export default function FacultyPanel({ isOpen, onClose, sessionTraces }) {
  const [pinInput, setPinInput] = useState('');
  const [verifiedPin, setVerifiedPin] = useState('');
  const [authError, setAuthError] = useState('');
  const [analytics, setAnalytics] = useState(null);
  const [csvUrl, setCsvUrl] = useState('');
  const [targetTable, setTargetTable] = useState('events');
  const [syncMessage, setSyncMessage] = useState(null);
  const [syncing, setSyncing] = useState(false);

  const loadAnalytics = async (pinToUse) => {
    try {
      const data = await fetchFacultyAnalytics(pinToUse);
      setAnalytics(data);
    } catch {
      setVerifiedPin('');
    }
  };

  useEffect(() => {
    if (isOpen && verifiedPin) {
      loadAnalytics(verifiedPin);
    }
  }, [isOpen, verifiedPin, sessionTraces.length]);

  if (!isOpen) return null;

  const handleUnlock = async (e) => {
    e.preventDefault();
    setAuthError('');
    const ok = await verifyFacultyPin(pinInput);
    if (ok) {
      setVerifiedPin(pinInput);
      setPinInput('');
      await loadAnalytics(pinInput);
    } else {
      setAuthError('Invalid PIN.');
    }
  };

  const handleSync = async (useDemoPayload = false, workbook = false) => {
    setSyncing(true);
    setSyncMessage(null);
    const res = await triggerFacultySheetSync(verifiedPin, {
      csv_url: useDemoPayload || workbook ? '' : csvUrl,
      target_table: workbook ? 'workbook' : useDemoPayload ? 'events' : targetTable,
      demo_csv_payload: useDemoPayload ? SAMPLE_SHEET_UPDATE_CSV : '',
    });
    setSyncing(false);
    if (res.ok) {
      setSyncMessage({
        ok: true,
        text: `Synced ${res.imported_count} Confirmed row(s), unpublished ${res.unpublished_count ?? 0}, rejected ${res.rejected_count}. ${(res.problems || []).join(' / ')}`,
      });
    } else {
      setSyncMessage({
        ok: false,
        text: `Sync failed (previous valid data retained): ${res.error}`,
      });
    }
    await loadAnalytics(verifiedPin);
  };

  return (
    <div className="bg-slate-900 text-slate-100 border-b border-slate-700 shadow-xl">
      <div className="max-w-5xl mx-auto px-4 py-5">
        <div className="flex items-center justify-between pb-3 border-b border-slate-800">
          <div className="flex items-center gap-2">
            {verifiedPin ? (
              <Unlock className="w-4 h-4 text-emerald-400" />
            ) : (
              <Lock className="w-4 h-4 text-amber-400" />
            )}
            <h3 className="font-bold text-sm tracking-wide uppercase">
              Faculty & Dean Diagnostics, Analytics & Google Sheets Sync
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="text-slate-400 hover:text-white p-1 rounded"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {!verifiedPin ? (
          <form onSubmit={handleUnlock} className="py-4 flex flex-wrap items-center gap-3">
            <span className="text-xs text-slate-300">
              Internal diagnostics and sync controls require authentication:
            </span>
            <input
              type="password"
              value={pinInput}
              onChange={(e) => setPinInput(e.target.value)}
              placeholder="Enter faculty PIN"
              className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white focus:outline-none focus:border-indigo-400"
            />
            <button
              type="submit"
              className="px-4 py-1.5 rounded-lg text-xs font-semibold bg-indigo-600 hover:bg-indigo-500 text-white transition"
            >
              Unlock Diagnostics
            </button>
            {authError && <span className="text-xs text-rose-400">{authError}</span>}
          </form>
        ) : (
          <div className="space-y-5 pt-4">
            {/* 1. Google Sheets Synchronization (Scenario 9) */}
            <div className="bg-slate-800/80 border border-slate-700 rounded-xl p-4">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                <div className="flex items-center gap-2 text-xs font-bold text-indigo-300 uppercase">
                  <RefreshCw className="w-4 h-4" />
                  <span>Google Sheets 60s Sync & Cache Invalidation (Scenario 9)</span>
                </div>
                <button
                  type="button"
                  disabled={syncing}
                  onClick={() => handleSync(false, true)}
                  className="px-3 py-1 rounded-lg text-xs font-semibold bg-indigo-600 hover:bg-indigo-500 text-white transition"
                >
                  {syncing ? 'Syncing...' : 'Sync Google Sheet now'}
                </button>
                <button
                  type="button"
                  disabled={syncing}
                  onClick={() => handleSync(true)}
                  className="px-3 py-1 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-500 text-white transition"
                >
                  {syncing ? 'Syncing...' : 'Simulate Faculty Sheet Update (1-Click Demo)'}
                </button>
              </div>
              <p className="text-xs text-slate-400 mb-3">
                Paste a published Google Sheet CSV URL (<code>File -&gt; Share -&gt; Publish to web -&gt; CSV</code>) or click the demo sync button above. Only <strong>Confirmed</strong> rows are imported; <strong>Pending</strong> drafts are blocked.
              </p>
              <div className="flex flex-wrap gap-2">
                <input
                  type="text"
                  value={csvUrl}
                  onChange={(e) => setCsvUrl(e.target.value)}
                  placeholder="https://docs.google.com/spreadsheets/d/.../export?format=csv&gid=0"
                  className="flex-1 min-w-[240px] bg-slate-900 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white"
                />
                <select
                  value={targetTable}
                  onChange={(e) => setTargetTable(e.target.value)}
                  className="bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-white"
                >
                  <option value="events">events</option>
                  <option value="stalls">stalls</option>
                  <option value="faqs">faqs</option>
                </select>
                <button
                  type="button"
                  disabled={syncing || !csvUrl.trim()}
                  onClick={() => handleSync(false)}
                  className="px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-indigo-600 hover:bg-indigo-500 text-white disabled:opacity-50"
                >
                  Sync Sheet URL
                </button>
              </div>
              {syncMessage && (
                <div
                  className={`mt-2.5 flex items-center gap-1.5 text-xs ${
                    syncMessage.ok ? 'text-emerald-400' : 'text-rose-400'
                  }`}
                >
                  {syncMessage.ok ? <CheckCircle2 className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
                  <span>{syncMessage.text}</span>
                </div>
              )}
            </div>

            {/* 2. Privacy-Conscious Visitor Analytics & Unanswered Logs */}
            {analytics && (
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <div className="bg-slate-800/80 border border-slate-700 rounded-xl p-4">
                  <div className="flex items-center gap-2 text-xs font-bold text-amber-300 uppercase mb-3">
                    <BarChart3 className="w-4 h-4" />
                    <span>Anonymous Usage & System Health Metrics</span>
                  </div>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5 text-xs">
                    <div className="bg-slate-900 p-2.5 rounded-lg">
                      <span className="text-slate-400 block">Total Queries</span>
                      <strong className="text-base text-white">{analytics.metrics.total_queries}</strong>
                    </div>
                    <div className="bg-slate-900 p-2.5 rounded-lg">
                      <span className="text-slate-400 block">Verified Answers</span>
                      <strong className="text-base text-emerald-400">{analytics.metrics.answered_queries}</strong>
                    </div>
                    <div className="bg-slate-900 p-2.5 rounded-lg">
                      <span className="text-slate-400 block">Unanswered Gaps</span>
                      <strong className="text-base text-rose-400">{analytics.metrics.unanswered_queries}</strong>
                    </div>
                    <div className="bg-slate-900 p-2.5 rounded-lg">
                      <span className="text-slate-400 block">Cache Hit Rate</span>
                      <strong className="text-base text-indigo-300">{analytics.metrics.cache_hit_rate_pct}%</strong>
                    </div>
                    <div className="bg-slate-900 p-2.5 rounded-lg">
                      <span className="text-slate-400 block">Avg Latency</span>
                      <strong className="text-base text-white">{analytics.metrics.avg_latency_ms} ms</strong>
                    </div>
                    <div className="bg-slate-900 p-2.5 rounded-lg">
                      <span className="text-slate-400 block">Cached Items</span>
                      <strong className="text-base text-white">{analytics.metrics.active_cache_entries}</strong>
                    </div>
                  </div>
                  {analytics.unanswered_questions.length > 0 && (
                    <div className="mt-3 pt-2.5 border-t border-slate-700">
                      <div className="text-[11px] font-semibold text-rose-300 mb-1">
                        Recent Unanswered Queries (For Faculty Review):
                      </div>
                      <ul className="space-y-1 text-xs text-slate-300 max-h-24 overflow-y-auto">
                        {analytics.unanswered_questions.map((u, i) => (
                          <li key={i}>• {u.query_text}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>

                {/* 3. Live LangGraph Agent Execution Trace */}
                <div className="bg-slate-800/80 border border-slate-700 rounded-xl p-4">
                  <div className="flex items-center gap-2 text-xs font-bold text-emerald-300 uppercase mb-2">
                    <Cpu className="w-4 h-4" />
                    <span>Live LangGraph Agent Execution Trace (Current Session)</span>
                  </div>
                  {sessionTraces.length === 0 ? (
                    <p className="text-xs text-slate-400">
                      Ask a question in the chat below to inspect intent routing, tool execution, and validation traces.
                    </p>
                  ) : (
                    <div className="space-y-2 max-h-44 overflow-y-auto text-xs">
                      {sessionTraces.slice().reverse().map((item, idx) => (
                        <div key={idx} className="bg-slate-900 border border-slate-700 rounded-lg p-2.5">
                          <div className="font-semibold text-indigo-300 mb-1">
                            Query: &ldquo;{item.query}&rdquo; ({item.latency_ms} ms)
                          </div>
                          {item.trace.map((step, sIdx) => (
                            <div key={sIdx} className="font-mono text-[11px] text-slate-300">
                              → {step}
                            </div>
                          ))}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}