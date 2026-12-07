import React, { useEffect, useState } from 'react';
import { ShieldAlert, PhoneCall, MapPin, ChevronDown, ChevronUp } from 'lucide-react';
import { fetchEmergencyContacts } from '../api/client';

export default function EmergencyBar({ forceOpen = false }) {
  const [contacts, setContacts] = useState([]);
  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    fetchEmergencyContacts().then(setContacts);
  }, []);

  useEffect(() => {
    if (forceOpen) setExpanded(true);
  }, [forceOpen]);

  return (
    <div className="bg-rose-50 border-b border-rose-200">
      <div className="max-w-5xl mx-auto px-4 py-2.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-rose-800 text-sm font-semibold">
            <ShieldAlert className="w-4 h-4 text-rose-600 shrink-0" />
            <span>Emergency, Medical & Help Desk Support (Verified Deterministic Directory)</span>
          </div>
          <button
            type="button"
            onClick={() => setExpanded((prev) => !prev)}
            className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-rose-600 text-white hover:bg-rose-700 transition"
          >
            <span>{expanded ? 'Hide Help Contacts' : 'View Emergency & Help Desk'}</span>
            {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
          </button>
        </div>

        {expanded && (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mt-3 pb-1">
            {contacts.map((item) => (
              <div
                key={item.contact_id}
                className="bg-white border border-rose-200 rounded-xl p-3 shadow-sm text-xs"
              >
                <div className="font-bold text-rose-900 text-sm mb-1">{item.service_name}</div>
                <div className="flex items-start gap-1.5 text-slate-700 mb-1">
                  <MapPin className="w-3.5 h-3.5 text-rose-500 shrink-0 mt-0.5" />
                  <span>{item.location}</span>
                </div>
                <div className="flex items-center justify-between text-slate-600 pt-1 border-t border-slate-100">
                  <span className="inline-flex items-center gap-1 font-medium text-slate-800">
                    <PhoneCall className="w-3.5 h-3.5 text-rose-500" />
                    {item.contact_details}
                  </span>
                  <span className="text-[11px] bg-rose-100 text-rose-800 px-2 py-0.5 rounded-full">
                    {item.availability}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
