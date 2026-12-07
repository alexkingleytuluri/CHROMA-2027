const API_BASE = 'http://127.0.0.1:8000';

export const STATIC_EMERGENCY_BACKUP = [
  {
    contact_id: 'EMG-STATIC-1',
    service_name: 'Central Help Desk & Lost and Found',
    location: '[SAMPLE DEMO DATA] Main Administrative Arch Information Booth',
    contact_details: 'colours@adityauniversity.in',
    availability: '08:00 AM - 10:00 PM',
  },
  {
    contact_id: 'EMG-STATIC-2',
    service_name: 'Official COLOURS 2027 Portal',
    location: 'Online Festival Information & Registration Portal',
    contact_details: 'https://colours.adityauniversity.in/',
    availability: '24x7',
  },
];

export async function fetchEmergencyContacts() {
  try {
    const res = await fetch(`${API_BASE}/api/emergency-contacts`);
    if (!res.ok) throw new Error('Failed to load emergency contacts');
    const data = await res.json();
    return data.results && data.results.length > 0 ? data.results : STATIC_EMERGENCY_BACKUP;
  } catch {
    return STATIC_EMERGENCY_BACKUP;
  }
}

export async function sendChatMessage(message, simulateLlmFailure = false) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 12000);

  try {
    const res = await fetch(`${API_BASE}/api/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message,
        simulate_llm_failure: simulateLlmFailure,
      }),
      signal: controller.signal,
    });
    clearTimeout(timeoutId);

    if (!res.ok) {
      throw new Error(`Server returned ${res.status}`);
    }
    return await res.json();
  } catch {
    clearTimeout(timeoutId);
    return {
      answer:
        'The backend AI service is currently unreachable. Please use the verified static festival resources below:',
      intent: 'network_fallback',
      tool_used: 'frontend_static_fallback',
      retrieval_source: 'Static Browser Fallback',
      card_type: 'static_fallback',
      cards: [
        {
          title: 'Official COLOURS 2027 Website',
          detail: 'Access official schedules, rules, and registrations directly.',
          url: 'https://colours.adityauniversity.in/',
        },
        {
          title: 'Central Help Desk',
          detail: '[SAMPLE DEMO DATA] Main Administrative Arch Information Booth (colours@adityauniversity.in)',
          url: 'https://colours.adityauniversity.in/',
        },
      ],
      sources: ['Static Fallback Registry'],
      is_verified_answer: true,
      is_fallback: true,
      latency_ms: 0,
      trace: [],
    };
  }
}

export async function verifyFacultyPin(pin) {
  const res = await fetch(`${API_BASE}/api/faculty/verify-pin`, {
    method: 'POST',
    headers: { 'X-Faculty-Pin': pin },
  });
  return res.ok;
}

export async function fetchFacultyAnalytics(pin) {
  const res = await fetch(`${API_BASE}/api/faculty/analytics`, {
    headers: { 'X-Faculty-Pin': pin },
  });
  if (!res.ok) throw new Error('Unauthorized');
  return await res.json();
}

export async function triggerFacultySheetSync(pin, payload) {
  const res = await fetch(`${API_BASE}/api/faculty/sync-now`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-Faculty-Pin': pin,
    },
    body: JSON.stringify(payload),
  });
  return await res.json();
}