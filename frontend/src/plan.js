import { useSyncExternalStore } from 'react';

// "My Plan": events a visitor saved. Stored only in this browser (nothing is sent to a server).
const KEY = 'chroma_my_plan';
const listeners = new Set();
let items = load();

function load() {
  try {
    const raw = JSON.parse(localStorage.getItem(KEY) || '[]');
    return Array.isArray(raw) ? raw : [];
  } catch {
    return [];
  }
}

function commit(next) {
  items = next;
  try {
    localStorage.setItem(KEY, JSON.stringify(items));
  } catch {
    /* storage blocked: keep the plan in memory for this visit */
  }
  listeners.forEach((fn) => fn());
}

export function toPlanItem(card) {
  return {
    event_name: card.event_name,
    category: card.category || '',
    festival_day: card.festival_day || '',
    event_date: card.event_date || '',
    start_time: card.start_time || '',
    end_time: card.end_time || '',
    venue_name: card.venue_name || '',
    fee: card.registration_fee || card.fee || '',
  };
}

export const isInPlan = (name) => items.some((i) => i.event_name === name);
export const addToPlan = (card) => {
  if (card?.event_name && !isInPlan(card.event_name)) commit([...items, toPlanItem(card)]);
};
export const removeFromPlan = (name) => commit(items.filter((i) => i.event_name !== name));
export const clearPlan = () => commit([]);

export function usePlan() {
  return useSyncExternalStore(
    (fn) => {
      listeners.add(fn);
      return () => listeners.delete(fn);
    },
    () => items,
  );
}

const minutes = (t) => {
  const m = /^(\d{1,2}):(\d{2})/.exec(t || '');
  return m ? Number(m[1]) * 60 + Number(m[2]) : null;
};

export const prettyTime = (t) => {
  const m = minutes(t);
  if (m === null) return t || '';
  const h = Math.floor(m / 60);
  return `${((h + 11) % 12) + 1}:${String(m % 60).padStart(2, '0')} ${h >= 12 ? 'PM' : 'AM'}`;
};

export const sortedPlan = (list) =>
  [...list].sort((a, b) => `${a.event_date} ${a.start_time}`.localeCompare(`${b.event_date} ${b.start_time}`));

/** Pairs of saved events that overlap in time on the same date. */
export function findClashes(list) {
  const out = [];
  for (let i = 0; i < list.length; i++) {
    for (let j = i + 1; j < list.length; j++) {
      const a = list[i];
      const b = list[j];
      if (!a.event_date || a.event_date !== b.event_date) continue;
      const [as, ae, bs, be] = [minutes(a.start_time), minutes(a.end_time), minutes(b.start_time), minutes(b.end_time)];
      if ([as, ae, bs, be].includes(null)) continue;
      if (as < be && bs < ae) out.push([a.event_name, b.event_name]);
    }
  }
  return out;
}

const esc = (s) => String(s).replace(/\\/g, '\\\\').replace(/[,;]/g, (c) => `\\${c}`).replace(/\n/g, '\\n');

/** Calendar file (.ics) that opens in Google Calendar, Outlook and phone calendars. */
export function buildIcs(list) {
  const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z$/, 'Z');
  const lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//CHROMA 2027//COLOURS 2027//EN', 'CALSCALE:GREGORIAN'];
  sortedPlan(list)
    .filter((i) => i.event_date && minutes(i.start_time) !== null && minutes(i.end_time) !== null)
    .forEach((i, n) => {
      const d = i.event_date.replace(/-/g, '');
      const t = (x) => x.replace(':', '').slice(0, 4) + '00';
      lines.push(
        'BEGIN:VEVENT',
        `UID:chroma-${d}-${n}-${i.event_name.replace(/\W+/g, '')}@colours2027`,
        `DTSTAMP:${stamp}`,
        `DTSTART:${d}T${t(i.start_time)}`,
        `DTEND:${d}T${t(i.end_time)}`,
        `SUMMARY:${esc(`${i.event_name} (COLOURS 2027)`)}`,
        `LOCATION:${esc(`${i.venue_name}, Aditya University, Surampalem`)}`,
        `DESCRIPTION:${esc('Timing is a sample until the organizers confirm it. Register on https://colours.adityauniversity.in/')}`,
        'END:VEVENT',
      );
    });
  lines.push('END:VCALENDAR');
  return lines.join('\r\n');
}

export function downloadIcs(list) {
  const url = URL.createObjectURL(new Blob([buildIcs(list)], { type: 'text/calendar;charset=utf-8' }));
  const a = document.createElement('a');
  a.href = url;
  a.download = 'my-colours-2027-plan.ics';
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
