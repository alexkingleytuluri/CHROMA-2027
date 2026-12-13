const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

export async function sendChatMessage(message, simulateLlmFailure = false, contextEvent = null, history = []) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 45000);

  try {
    const res = await fetch(`${API_BASE}/api/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message,
        simulate_llm_failure: simulateLlmFailure,
        context_event: contextEvent,
        history,
      }),
      signal: controller.signal,
    });
    clearTimeout(timeoutId);

    if (res.status === 429) {
      return {
        answer: 'You are sending messages very quickly. Please wait a few seconds and try again.',
        intent: 'rate_limited',
        tool_used: 'none',
        retrieval_source: 'none',
        card_type: 'none',
        cards: [],
        sources: [],
        is_verified_answer: true,
        is_fallback: false,
        latency_ms: 0,
        trace: ['Rate limit reached for this visitor'],
      };
    }
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }
    return await res.json();
  } catch (err) {
    clearTimeout(timeoutId);
    return {
      answer:
        'The backend AI service is temporarily unreachable. Please use the verified static festival resources below:',
      intent: 'frontend_static_fallback',
      tool_used: 'frontend_static_fallback',
      retrieval_source: 'Static Fallback Registry',
      card_type: 'static_fallback',
      cards: [
        {
          title: 'Official COLOURS 2027 Website',
          detail: 'Access all 32 events, room numbers, fees, and registrations directly.',
          url: 'https://colours.adityauniversity.in/',
        },
        {
          title: 'Arena Faculty Coordinators',
          detail:
            'Culturals: Dr. N Ram Babu (8473917384) | Sports: Dr. N Ravi (9912393905) | Creo: Dr. B Srinivas (9866732745) | Fete: Mr. J D Venkatesh (7036266661)',
          url: 'https://colours.adityauniversity.in/',
        },
      ],
      sources: ['colours.adityauniversity.in'],
      is_verified_answer: true,
      is_fallback: true,
      latency_ms: 0,
      trace: [`Frontend Fallback: ${err.message}`],
    };
  }
}

export async function fetchHealthStatus() {
  try {
    const res = await fetch(`${API_BASE}/health`);
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

export async function fetchEmergencyContacts() {
  try {
    const res = await fetch(`${API_BASE}/api/emergency-contacts`);
    if (!res.ok) return [];
    const data = await res.json();
    return data.results || [];
  } catch {
    return [];
  }
}

export async function verifyFacultyPin(pin) {
  try {
    const res = await fetch(`${API_BASE}/api/faculty/analytics`, {
      headers: { 'X-Faculty-Pin': pin },
    });
    return res.ok;
  } catch {
    return false;
  }
}

export async function fetchFacultyAnalytics(pin) {
  const res = await fetch(`${API_BASE}/api/faculty/analytics`, {
    headers: { 'X-Faculty-Pin': pin },
  });
  if (!res.ok) {
    throw new Error('Invalid Faculty PIN');
  }
  return await res.json();
}

export async function triggerFacultySheetSync(pin, payload) {
  try {
    const res = await fetch(`${API_BASE}/api/faculty/sync-now`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Faculty-Pin': pin,
      },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      return { ok: false, error: data.detail || 'Sync failed' };
    }
    return data;
  } catch (err) {
    return { ok: false, error: err.message };
  }
}
export async function fetchDatabaseSummary() {
  try {
    const res = await fetch(`${API_BASE}/api/database-summary`);
    if (!res.ok) return null;
    return (await res.json()).confirmed_record_counts || null;
  } catch {
    return null;
  }
}
