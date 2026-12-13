import React, { useState } from 'react';
import {
  Calendar,
  Clock,
  MapPin,
  ExternalLink,
  Store,
  AlertTriangle,
  Users,
  BookOpen,
  IndianRupee,
  CalendarPlus,
  CalendarCheck,
} from 'lucide-react';
import { addToPlan, removeFromPlan, usePlan } from '../plan';

const CATEGORY_COLORS = {
  Culturals: 'bg-fuchsia-100 text-fuchsia-800 border-fuchsia-200',
  Sports: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  Creo: 'bg-amber-100 text-amber-800 border-amber-200',
  Fete: 'bg-sky-100 text-sky-800 border-sky-200',
};

// Demo link: opens the festival homepage until the website team provides a link for each event
const REGISTER_URL = 'https://colours.adityauniversity.in/';

function RegisterButton({ name }) {
  return (
    <a
      href={REGISTER_URL}
      target="_blank"
      rel="noreferrer"
      aria-label={`Register for ${name}`}
      className="flex-1 flex items-center justify-center gap-1.5 px-2 py-2 rounded-lg text-xs font-semibold whitespace-nowrap bg-indigo-600 text-white hover:bg-indigo-700 transition"
    >
      Register <ExternalLink className="w-3.5 h-3.5" />
    </a>
  );
}

function PlanButton({ card }) {
  const plan = usePlan();
  const saved = plan.some((i) => i.event_name === card.event_name);
  return (
    <button
      type="button"
      onClick={() => (saved ? removeFromPlan(card.event_name) : addToPlan(card))}
      aria-pressed={saved}
      className={`flex-1 flex items-center justify-center gap-1.5 px-2 py-2 rounded-lg text-xs font-semibold whitespace-nowrap border transition ${
        saved ? 'bg-emerald-50 border-emerald-300 text-emerald-800' : 'bg-white border-indigo-300 text-indigo-700 hover:bg-indigo-50'
      }`}
    >
      {saved ? <CalendarCheck className="w-3.5 h-3.5" /> : <CalendarPlus className="w-3.5 h-3.5" />}
      {saved ? 'In My Plan' : 'Add to Plan'}
    </button>
  );
}

function CardActions({ card }) {
  return (
    <div className="mt-2.5 flex gap-2">
      <PlanButton card={card} />
      <RegisterButton name={card.event_name} />
    </div>
  );
}

export default function ResultCards({ cardType, cards: allCards }) {
  const [showAll, setShowAll] = useState(false);
  if (!allCards || allCards.length === 0) return null;
  const limit = ['event', 'venue', 'schedule', 'registration'].includes(cardType) ? 3 : allCards.length;
  const cards = showAll ? allCards : allCards.slice(0, limit);
  const toggle = allCards.length > limit && (
    <button type="button" onClick={() => setShowAll(!showAll)} className="mt-2 w-full text-xs font-semibold text-indigo-700 py-1.5">
      {showAll ? 'Show fewer' : `Show all ${allCards.length}`}
    </button>
  );

  if (cardType === 'event') {
    return (
      <div className="grid grid-cols-1  gap-3 mt-3">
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
            {ev.description?.includes(':') && <p className="text-xs text-slate-600 mb-2.5">{ev.description.split('. ').slice(1).join('. ')}</p>}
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
                    {ev.festival_day} · {ev.start_time} – {ev.end_time} (sample)
                  </span>
                </div>
              )}
            </div>
            <CardActions card={ev} />
          </div>
        ))}
        {toggle}
      </div>
    );
  }

  if (cardType === 'schedule' || cardType === 'clash' || cardType === 'plan') {
    return (
      <div className="space-y-2.5 mt-3">
        {cardType === 'clash' && (
          <div className="flex items-center gap-2 text-xs font-medium bg-amber-50 border border-amber-200 text-amber-900 px-3 py-2 rounded-lg">
            <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" />
            <span>Read-only schedule comparison: CHROMA does not make participation choices or estimate travel times.</span>
          </div>
        )}
        {cardType === 'plan' && (
          <button
            type="button"
            onClick={() => cards.forEach(addToPlan)}
            className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg text-xs font-bold bg-emerald-600 text-white hover:bg-emerald-700"
          >
            <CalendarPlus className="w-4 h-4" /> Add this whole plan to My Plan
          </button>
        )}
        <div className="grid grid-cols-1  gap-3">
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
              {cardType === 'plan' && (
                <div className="mt-2 text-xs font-semibold text-indigo-700">
                  {sch.team_size} · {sch.entrants} of you · about ₹{sch.estimated_cost}
                </div>
              )}
              <CardActions card={sch} />
            </div>
          ))}
        </div>
        {toggle}
      </div>
    );
  }

  if (cardType === 'venue') {
    return (
      <div className="grid grid-cols-1  gap-3 mt-3">
        {cards.map((v, idx) => (
          <div key={`${v.venue_id}-${idx}`} className="bg-white border border-slate-200 rounded-xl p-3.5 shadow-sm">
            <div className="font-bold text-slate-900 text-sm">{v.venue_name}</div>
            {v.event_name && (
              <div className="text-xs text-slate-700 mt-1.5">
                <strong>{v.event_name}</strong> {v.registration_fee ? `· ${v.registration_fee}` : ''}
              </div>
            )}
            {v.map_url && (
              <a
                href={v.map_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 text-xs font-semibold text-indigo-600 hover:text-indigo-800"
              >
                <MapPin className="w-3.5 h-3.5" />
                <span>Open map</span>
                <ExternalLink className="w-3 h-3" />
              </a>
            )}
            {v.event_name && (
              <div className="mt-2.5 flex">
                <RegisterButton name={v.event_name} />
              </div>
            )}
          </div>
        ))}
        {toggle}
      </div>
    );
  }

  if (cardType === 'stall') {
    return (
      <div className="space-y-2 mt-3">
        <div className="grid grid-cols-1  gap-3">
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
      <div className="space-y-2.5 mt-3">
        {cards.map((reg) => (
          <div key={reg.reg_id} className="bg-white border border-emerald-200 rounded-xl p-3.5 shadow-sm text-xs text-slate-700">
            <div className="font-bold text-slate-900 text-sm mb-1">{reg.event_name}</div>
            <div>{reg.team_size} · <strong className="text-indigo-700">{reg.fee}</strong></div>
            <div>{reg.venue_name}</div>
            <CardActions card={{ ...reg, registration_fee: reg.fee }} />
          </div>
        ))}
        {toggle}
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
      <div className="grid grid-cols-1  gap-3 mt-3">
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
      <div className="grid grid-cols-1  gap-3 mt-3">
        {cards.map((c) => {
          const value = (c.contact_details || '').trim();
          const isPhone = /^\d{10}$/.test(value);
          const href = isPhone ? `tel:${value}` : value.includes('@') ? `mailto:${value}` : undefined;
          return (
            <div key={c.contact_id} className="bg-rose-50/70 border border-rose-200 rounded-xl p-3.5 shadow-sm">
              <div className="font-bold text-rose-950 text-sm mb-1">{c.service_name}</div>
              <div className="text-xs text-slate-700 mb-2">{c.location}</div>
              <a
                href={href}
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