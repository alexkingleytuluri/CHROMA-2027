import { useEffect, useRef, useState } from 'react';

const GREETINGS = [
  "Hi! I'm CHROMA 👋",
  'Ask me about events',
  'Find stalls & venues',
  'Plan your fest with me!',
  'Check clashes in a tap',
];

/**
 * Animated robot mascot that replaces the plain "Ask CHROMA" button.
 * Pure SVG + CSS: floats, blinks, waves, pulses its antenna, and its eyes
 * follow the pointer. Respects "reduce motion" settings.
 */
export default function RobotLauncher({ onOpen }) {
  const eyesRef = useRef(null);
  const [greetIndex, setGreetIndex] = useState(0);
  const [bubbleVisible, setBubbleVisible] = useState(false);

  // Eyes follow the pointer (small, clamped movement)
  useEffect(() => {
    const onMove = (e) => {
      const el = eyesRef.current;
      if (!el) return;
      const r = el.getBoundingClientRect();
      const dx = e.clientX - (r.left + r.width / 2);
      const dy = e.clientY - (r.top + r.height / 2);
      const dist = Math.max(Math.hypot(dx, dy), 1);
      const k = Math.min(dist, 160) / 160;
      el.style.transform = `translate(${(dx / dist) * 3.5 * k}px, ${(dy / dist) * 2.5 * k}px)`;
    };
    window.addEventListener('pointermove', onMove);
    return () => window.removeEventListener('pointermove', onMove);
  }, []);

  // Greeting bubble: appears shortly after load, then rotates messages
  useEffect(() => {
    const first = setTimeout(() => setBubbleVisible(true), 1200);
    const rotate = setInterval(() => {
      setBubbleVisible(false);
      setTimeout(() => {
        setGreetIndex((i) => (i + 1) % GREETINGS.length);
        setBubbleVisible(true);
      }, 400);
    }, 4500);
    return () => {
      clearTimeout(first);
      clearInterval(rotate);
    };
  }, []);

  return (
    <div className="fixed z-50 right-3 bottom-3 sm:right-5 sm:bottom-5 flex flex-col items-end">
      <style>{`
        @keyframes chroma-float { 0%,100% { transform: translateY(0) } 50% { transform: translateY(-9px) } }
        @keyframes chroma-blink { 0%,92%,100% { transform: scaleY(1) } 95% { transform: scaleY(0.1) } }
        @keyframes chroma-wave { 0%,100% { transform: rotate(0deg) } 20% { transform: rotate(-35deg) } 40% { transform: rotate(10deg) } 60% { transform: rotate(-35deg) } 80% { transform: rotate(5deg) } }
        @keyframes chroma-ping { 0% { transform: scale(0.9); opacity: .55 } 100% { transform: scale(1.5); opacity: 0 } }
        @keyframes chroma-antenna { 0%,100% { opacity: 1; r: 4 } 50% { opacity: .45; r: 5.5 } }
        @keyframes chroma-shadow { 0%,100% { transform: scaleX(1); opacity: .28 } 50% { transform: scaleX(.75); opacity: .14 } }
        @keyframes chroma-pop { from { opacity: 0; transform: translateY(6px) scale(.95) } to { opacity: 1; transform: none } }
        .chroma-float { animation: chroma-float 3.2s ease-in-out infinite; }
        .chroma-blink { transform-origin: center; transform-box: fill-box; animation: chroma-blink 4.5s infinite; }
        .chroma-wave { transform-origin: 8px 6px; transform-box: view-box; animation: chroma-wave 3.2s ease-in-out 1s infinite; }
        .chroma-ping { animation: chroma-ping 2.4s ease-out infinite; }
        .chroma-antenna { animation: chroma-antenna 1.4s ease-in-out infinite; }
        .chroma-shadow { transform-origin: center; animation: chroma-shadow 3.2s ease-in-out infinite; }
        .chroma-bubble { animation: chroma-pop .3s ease-out both; }
        @media (prefers-reduced-motion: reduce) {
          .chroma-float, .chroma-blink, .chroma-wave, .chroma-ping, .chroma-antenna, .chroma-shadow { animation: none !important; }
        }
      `}</style>

      {bubbleVisible && (
        <div className="chroma-bubble mb-2 mr-2 max-w-[200px] rounded-2xl rounded-br-sm bg-white px-3.5 py-2 text-xs font-semibold text-slate-800 shadow-lg ring-1 ring-slate-200">
          {GREETINGS[greetIndex]}
        </div>
      )}

      <button
        type="button"
        onClick={onOpen}
        aria-label="Open CHROMA chat assistant"
        title="Chat with CHROMA"
        className="group relative block h-[104px] w-[96px] cursor-pointer bg-transparent focus:outline-none focus-visible:ring-4 focus-visible:ring-indigo-300 rounded-3xl"
      >
        {/* attention ring */}
        <span className="pointer-events-none absolute inset-0 flex items-center justify-center pb-3">
          <span className="chroma-ping block h-16 w-16 rounded-full bg-fuchsia-500/40" />
        </span>

        <span className="chroma-float absolute inset-0 block transition-transform duration-200 group-hover:scale-110">
          <svg viewBox="0 0 96 104" className="h-full w-full drop-shadow-xl" role="img" aria-hidden="true">
            <defs>
              <linearGradient id="chromaBody" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0" stopColor="#4338ca" />
                <stop offset="0.55" stopColor="#7e22ce" />
                <stop offset="1" stopColor="#c026d3" />
              </linearGradient>
              <linearGradient id="chromaFace" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stopColor="#0f172a" />
                <stop offset="1" stopColor="#1e1b4b" />
              </linearGradient>
            </defs>

            {/* antenna */}
            <line x1="48" y1="14" x2="48" y2="24" stroke="#a5b4fc" strokeWidth="3" strokeLinecap="round" />
            <circle className="chroma-antenna" cx="48" cy="10" r="4" fill="#67e8f9" />

            {/* ears */}
            <rect x="11" y="42" width="7" height="16" rx="3.5" fill="#a5b4fc" />
            <rect x="78" y="42" width="7" height="16" rx="3.5" fill="#a5b4fc" />

            {/* head */}
            <rect x="16" y="24" width="64" height="48" rx="18" fill="url(#chromaBody)" />
            <rect x="16" y="24" width="64" height="48" rx="18" fill="none" stroke="#ffffff" strokeOpacity="0.35" strokeWidth="1.5" />

            {/* face screen */}
            <rect x="23" y="31" width="50" height="33" rx="12" fill="url(#chromaFace)" />

            {/* eyes (follow pointer) */}
            <g ref={eyesRef} style={{ transition: 'transform 0.08s linear' }}>
              <g className="chroma-blink">
                <ellipse cx="38" cy="45" rx="5" ry="6" fill="#67e8f9" />
                <ellipse cx="58" cy="45" rx="5" ry="6" fill="#67e8f9" />
                <circle cx="39.5" cy="43" r="1.6" fill="#ffffff" />
                <circle cx="59.5" cy="43" r="1.6" fill="#ffffff" />
              </g>
            </g>

            {/* smile + blush */}
            <path d="M40 55 Q48 61 56 55" fill="none" stroke="#67e8f9" strokeWidth="2.5" strokeLinecap="round" />
            <circle cx="30" cy="54" r="3" fill="#f0abfc" opacity="0.55" />
            <circle cx="66" cy="54" r="3" fill="#f0abfc" opacity="0.55" />

            {/* body */}
            <rect x="30" y="74" width="36" height="22" rx="10" fill="url(#chromaBody)" />
            <circle cx="48" cy="85" r="4" fill="#67e8f9" opacity="0.9" />

            {/* waving arm (right side) */}
            <g transform="translate(66 78)">
              <g className="chroma-wave">
                <rect x="4" y="-2" width="7" height="20" rx="3.5" fill="#a5b4fc" transform="rotate(-25 8 6)" />
                <circle cx="13" cy="-4" r="5" fill="#e0e7ff" />
              </g>
            </g>
            {/* other arm */}
            <rect x="20" y="76" width="7" height="16" rx="3.5" fill="#a5b4fc" transform="rotate(12 23 80)" />
          </svg>
        </span>

        <span className="chroma-shadow pointer-events-none absolute bottom-0 left-1/2 h-2 w-12 -translate-x-1/2 rounded-full bg-slate-900/40 blur-[2px]" />
      </button>
    </div>
  );
}
