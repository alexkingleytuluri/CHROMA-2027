import React from 'react';
import {
  Calendar,
  Clock,
  MapPin,
  ExternalLink,
  Store,
  CheckCircle2,
  AlertTriangle,
  Users,
  BookOpen,
  ShieldCheck,
  IndianRupee,
} from 'lucide-react';

const CATEGORY_COLORS = {
  Culturals: 'bg-fuchsia-100 text-fuchsia-800 border-fuchsia-200',
  Sports: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  Creo: 'bg-amber-100 text-amber-800 border-amber-200',
  Fete: 'bg-sky-100 text-sky-800 border-sky-200',
};

export default function ResultCards({ cardType, cards }) {
  if (!cards || cards.length === 0) return null;

  if (cardType === 'event') {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mt-3">
        {cards.map((ev, idx) => (
          <div key={ev.event_id || idx} className="bg-white border border-slate-200 rounded-xl p-3.5 shadow-sm">
            <div className="flex items-center justify-between gap-2 mb-1.5">
              <span className="font-bold text-slate-900 text-sm">{ev.event_name}</span>
              <span
                className={`text-[11px] font-semibold px-2.5 py-0.5 rounded-full border shrink-0 ${
                  CATEGORY_COLORS[ev.category] || 'bg-slate-100 text-slate-700 border-slate-200'
                }`}
              >
                {ev.category}
              </span>
            </div>
            <p className="text-xs text-slate-600 mb-2.5">{ev.description}</p>
            <div className="space-y-1 text-xs text-slate-700 border-t border-slate-100 pt-2">
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5">
                  <Users className="w-3.5 h-3.5 text-emerald-600" />
                  <span>{ev.team_size}</span>
                </span>
                {ev.registration_fee && (
                  <span className="inline-flex items-center gap-1 font-semibold text-indigo-700 bg-indigo-50 px-2 py-0.5 rounded">
                    <IndianRupee className="w-3 h-3" />
                    <span>{ev.registration_fee.replace(/^₹/, '')}</span>
                  </span>
                )}
              </div>
              {ev.venue_name && (
                <div className="flex items-start gap-1.5 pt-0.5">
                  <MapPin className="w-3.5 h-3.5 text-rose-500 shrink-0 mt-0.5" />
                  <span>{ev.venue_name}</span>
                </div>
              )}
              {ev.event_date && (
                <div className="flex items-center gap-1.5 text-slate-500">
                  <Calendar className="w-3.5 h-3.5 text-indigo-500" />
                  <span>
                    {ev.festival_day} ({ev.event_date}) · {ev.start_time} – {ev.end_time}
                  </span>
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    );
  }

  if (cardType === 'schedule' || cardType === 'clash') {
    return (
      <div className="space-y-2.5 mt-3">
        {cardType === 'clash' && (
          <div className="flex items-center gap-2 text-xs font-medium bg-amber-50 border border-amber-200 text-amber-900 px-3 py-2 rounded-lg">
            <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" />
            <span>Read-only schedule comparison: CHROMA does not make participation choices or estimate travel times.</span>
          </div>
        )}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {cards.map((sch, idx) => (
            <div key={sch.schedule_id || idx} className="bg-white border border-indigo-100 rounded-xl p-3.5 shadow-sm">
              <div className="flex items-center justify-between mb-1">
                <span className="font-bold text-slate-900 text-sm">{sch.event_name}</span>
                <span className="text-[11px] font-semibold bg-indigo-50 text-indigo-700 px-2 py-0.5 rounded-full">
                  {sch.festival_day}
                </span>
              </div>
              <div className="space-y-1 text-xs text-slate-700 mt-2">
                <div className="flex items-center gap-1.5">
                  <Calendar className="w-3.5 h-3.5 text-indigo-500" />
                  <span>{sch.event_date}</span>
                  <Clock className="w-3.5 h-3.5 text-indigo-500 ml-2" />
                  <span className="font-semibold">
                    {sch.start_time} – {sch.end_time}
                  </span>
                </div>
                <div className="flex items-start gap-1.5">
                  <MapPin className="w-3.5 h-3.5 text-rose-500 shrink-0 mt-0.5" />
                  <span>{sch.venue_name}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (cardType === 'venue') {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mt-3">
        {cards.map((v, idx) => (
          <div key={`${v.venue_id}-${idx}`} className="bg-white border border-slate-200 rounded-xl p-3.5 shadow-sm">
            <div className="font-bold text-slate-900 text-sm">{v.venue_name}</div>
            <div className="text-xs font-medium text-indigo-700 mb-1.5">{v.campus_zone}</div>
            {v.event_name && (
              <div className="text-xs bg-slate-100 text-slate-800 px-2.5 py-1 rounded-md mb-2">
                Event: <strong>{v.event_name}</strong> {v.registration_fee ? `(${v.registration_fee})` : ''}
              </div>
            )}
            <p className="text-xs text-slate-600 mb-2.5">
              <strong>Landmark:</strong> {v.landmark}
            </p>
            {v.map_url && (
              <a
                href={v.map_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 text-xs font-semibold text-indigo-600 hover:text-indigo-800"
              >
                <MapPin className="w-3.5 h-3.5" />
                <span>Open Verified Map Pin</span>
                <ExternalLink className="w-3 h-3" />
              </a>
            )}
          </div>
        ))}
      </div>
    );
  }

  if (cardType === 'stall') {
    return (
      <div className="space-y-2 mt-3">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {cards.map((st) => (
            <div key={st.stall_id} className="bg-white border border-amber-200 rounded-xl p-3.5 shadow-sm">
              <div className="flex items-center justify-between gap-2 mb-1">
                <span className="inline-flex items-center gap-1.5 font-bold text-slate-900 text-sm">
                  <Store className="w-4 h-4 text-amber-600" />
                  {st.stall_number}: {st.stall_name}
                </span>
                <span className="text-[11px] font-semibold bg-amber-100 text-amber-900 px-2 py-0.5 rounded-full">
                  {st.category}
                </span>
              </div>
              <p className="text-xs text-slate-700 my-1.5">
                <strong>Listed Items:</strong> {st.listed_items}
              </p>
              <div className="text-xs text-slate-600 border-t border-slate-100 pt-1.5">
                <strong>Location:</strong> {st.campus_zone} — {st.landmark}
              </div>
            </div>
          ))}
        </div>
        <p className="text-[11px] text-slate-500">
          Static organizer-provided directory only (no live inventory or stock tracking).
        </p>
      </div>
    );
  }

  if (cardType === 'registration') {
    return (
      <div className="space-y-3 mt-3">
        {cards.map((reg) => {
          const steps = (reg.checklist || '').split('|').map((s) => s.trim()).filter(Boolean);
          return (
            <div key={reg.reg_id} className="bg-white border border-emerald-200 rounded-xl p-4 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                <h4 className="font-bold text-slate-900 text-sm">{reg.event_name} — Registration Guide</h4>
                <span className="inline-flex items-center gap-1 text-[11px] font-semibold bg-emerald-50 text-emerald-800 border border-emerald-200 px-2.5 py-0.5 rounded-full">
                  <ShieldCheck className="w-3.5 h-3.5" />
                  Read-Only Redirect
                </span>
              </div>
              <p className="text-xs text-slate-700 mb-2">{reg.procedure}</p>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 bg-slate-50 p-2.5 rounded-lg text-xs mb-2.5">
                <div>
                  <span className="text-slate-500 block">Participation</span>
                  <strong className="text-slate-800">{reg.team_size}</strong>
                </div>
                <div>
                  <span className="text-slate-500 block">Official Fee</span>
                  <strong className="text-indigo-700">{reg.fee}</strong>
                </div>
                <div>
                  <span className="text-slate-500 block">Venue</span>
                  <strong className="text-slate-800">{reg.venue_name || 'See Official Portal'}</strong>
                </div>
              </div>
              {steps.length > 0 && (
                <div className="mb-3">
                  <div className="text-xs font-semibold text-slate-800 mb-1">Checklist:</div>
                  <ul className="space-y-1">
                    {steps.map((step, i) => (
                      <li key={i} className="flex items-center gap-1.5 text-xs text-slate-700">
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0" />
                        <span>{step}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              <a
                href={reg.official_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold bg-indigo-600 text-white hover:bg-indigo-700 transition"
              >
                <span>Register on colours.adityauniversity.in</span>
                <ExternalLink className="w-3.5 h-3.5" />
              </a>
            </div>
          );
        })}
      </div>
    );
  }

  if (cardType === 'faq') {
    return (
      <div className="space-y-2.5 mt-3">
        {cards.map((item, idx) => (
          <div key={item.faq_id || idx} className="bg-white border border-slate-200 rounded-xl p-3.5 shadow-sm">
            <div className="flex items-center gap-1.5 text-xs font-bold text-indigo-800 mb-1">
              <BookOpen className="w-3.5 h-3.5 text-indigo-600" />
              <span>{item.question}</span>
            </div>
            <p className="text-xs text-slate-700 mb-1.5">{item.answer}</p>
            <div className="text-[11px] text-slate-500">
              Source: {item.source} · Updated: {item.last_updated}
            </div>
          </div>
        ))}
      </div>
    );
  }

  if (cardType === 'static_fallback') {
    return (
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mt-3">
        {cards.map((item, idx) => (
          <div key={idx} className="bg-amber-50 border border-amber-200 rounded-xl p-3.5">
            <div className="font-bold text-amber-950 text-sm mb-1">{item.title}</div>
            <p className="text-xs text-amber-900 mb-2">{item.detail}</p>
            {item.url && (
              <a
                href={item.url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-xs font-semibold text-amber-900 underline"
              >
                <span>Visit Official Portal</span>
                <ExternalLink className="w-3 h-3" />
              </a>
            )}
          </div>
        ))}
      </div>
    );
  }

  if (cardType === 'emergency') {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mt-3">
        {cards.map((c) => {
          const isPhone = /^\d{10}$/.test((c.contact_details || '').trim());
          return (
            <div key={c.contact_id} className="bg-rose-50/70 border border-rose-200 rounded-xl p-3.5 shadow-sm">
              <div className="font-bold text-rose-950 text-sm mb-1">{c.service_name}</div>
              <div className="text-xs text-slate-700 mb-2">{c.location}</div>
              <a
                href={isPhone ? `tel:${c.contact_details}` : `mailto:${c.contact_details}`}
                className="inline-flex items-center gap-1.5 text-xs font-bold text-rose-700 bg-white border border-rose-200 px-2.5 py-1 rounded-lg hover:bg-rose-100 transition"
              >
                <span>{c.contact_details}</span>
              </a>
            </div>
          );
        })}
      </div>
    );
  }

  return null;
}