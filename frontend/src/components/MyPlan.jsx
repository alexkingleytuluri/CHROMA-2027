import React from 'react';
import { CalendarCheck, Download, Trash2, X, AlertTriangle, MapPin, Clock } from 'lucide-react';
import { usePlan, removeFromPlan, clearPlan, findClashes, sortedPlan, prettyTime, downloadIcs } from '../plan';

export default function MyPlan({ onClose }) {
  const plan = usePlan();
  const sorted = sortedPlan(plan);
  const clashes = findClashes(plan);
  const clashing = new Set(clashes.flat());
  const days = [...new Set(sorted.map((i) => i.festival_day || 'Day not set'))];

  return (
    <div className="absolute inset-0 z-10 bg-white flex flex-col">
      <div className="bg-gradient-to-r from-indigo-700 via-purple-700 to-fuchsia-600 px-5 py-4 text-white flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <CalendarCheck className="w-5 h-5 text-amber-300" />
          <div>
            <h2 className="font-bold text-base leading-tight">My Plan</h2>
            <p className="text-xs text-indigo-100">{plan.length} saved · stored only in this browser</p>
          </div>
        </div>
        <button type="button" onClick={onClose} aria-label="Back to chat" className="p-1.5 rounded-lg hover:bg-white/15">
          <X className="w-5 h-5" />
        </button>
      </div>

      <div className="flex-1 min-h-0 overflow-y-auto p-4 bg-slate-50/60 space-y-4">
        {plan.length === 0 && (
          <div className="text-center text-sm text-slate-600 pt-10 px-4">
            <CalendarCheck className="w-10 h-10 mx-auto text-indigo-300 mb-3" />
            <p className="font-semibold text-slate-800">Nothing saved yet</p>
            <p className="mt-1 text-xs">Tap “Add to My Plan” on any event card, or ask CHROMA to “Plan my fest” and add the whole plan.</p>
          </div>
        )}

        {clashes.length > 0 && (
          <div className="flex gap-2 text-xs bg-amber-50 border border-amber-300 text-amber-900 px-3 py-2.5 rounded-lg">
            <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
            <div>
              <strong>Time clash in your plan</strong>
              {clashes.map(([a, b]) => (
                <div key={a + b}>
                  {a} and {b} overlap.
                </div>
              ))}
            </div>
          </div>
        )}

        {days.map((day) => (
          <div key={day}>
            <div className="text-[11px] font-bold uppercase tracking-wide text-indigo-700 mb-1.5">
              {day}
              {sorted.find((i) => (i.festival_day || 'Day not set') === day)?.event_date ? ` · ${sorted.find((i) => (i.festival_day || 'Day not set') === day).event_date}` : ''}
            </div>
            <div className="space-y-2">
              {sorted
                .filter((i) => (i.festival_day || 'Day not set') === day)
                .map((i) => (
                  <div key={i.event_name} className={`bg-white rounded-xl p-3 shadow-sm border ${clashing.has(i.event_name) ? 'border-amber-300' : 'border-slate-200'}`}>
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="font-bold text-sm text-slate-900">{i.event_name}</div>
                        <div className="text-[11px] text-slate-500">{[i.category, i.fee].filter(Boolean).join(' · ')}</div>
                      </div>
                      <button type="button" onClick={() => removeFromPlan(i.event_name)} aria-label={`Remove ${i.event_name}`} className="p-1 text-slate-400 hover:text-rose-600">
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                    <div className="mt-1.5 space-y-0.5 text-xs text-slate-700">
                      {i.start_time && (
                        <div className="flex items-center gap-1.5">
                          <Clock className="w-3.5 h-3.5 text-indigo-500" />
                          {prettyTime(i.start_time)} – {prettyTime(i.end_time)}
                        </div>
                      )}
                      {i.venue_name && (
                        <div className="flex items-start gap-1.5">
                          <MapPin className="w-3.5 h-3.5 text-rose-500 shrink-0 mt-0.5" />
                          {i.venue_name}
                        </div>
                      )}
                    </div>
                  </div>
                ))}
            </div>
          </div>
        ))}

        {plan.length > 0 && (
          <p className="text-[11px] text-slate-500">Timings are sample data until the organizers confirm them. Registration is done on the official website.</p>
        )}
      </div>

      {plan.length > 0 && (
        <div className="border-t border-slate-200 bg-white p-3 flex gap-2">
          <button type="button" onClick={() => downloadIcs(plan)} className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-xl text-sm font-semibold bg-indigo-600 text-white hover:bg-indigo-700">
            <Download className="w-4 h-4" /> Add to calendar
          </button>
          <button type="button" onClick={clearPlan} className="px-3 py-2.5 rounded-xl text-sm font-semibold border border-slate-300 text-slate-700 hover:bg-slate-100">
            Clear
          </button>
        </div>
      )}
    </div>
  );
}
