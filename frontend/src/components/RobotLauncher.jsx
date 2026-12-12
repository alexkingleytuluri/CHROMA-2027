import { useEffect, useRef, useState } from 'react';

const GREETINGS = [
  "Hi! I'm CHROMA 👋",
  'Ask me about events',
  'Find stalls & venues',
  'Plan your fest with me!',
  'Check clashes in a tap',
];

// Random idle actions: [name, duration in ms]
const ACTIONS = [
  ['wave', 2500],
  ['jump', 1300],
  ['dance', 2600],
  ['look', 2400],
  ['spin', 1200],
  ['wave', 2500],
  ['jump', 1300],
];
const HAPPY = new Set(['jump', 'dance', 'spin', 'cheer']);

/**
 * Animated robot mascot launcher. Pure SVG + CSS.
 * - Floats, blinks, pulses its antenna.
 * - Randomly waves, jumps, dances, spins and looks around.
 * - Head tilts and eyes follow the pointer; cheers (both arms up) on hover.
 * - Reacts when the pointer comes close; respects "reduce motion".
 */
export default function RobotLauncher({ onOpen }) {
  const rootRef = useRef(null);
  const eyesRef = useRef(null);
  const hoverRef = useRef(false);
  const [act, setAct] = useState('wave');
  const [hover, setHover] = useState(false);
  const [greetIndex, setGreetIndex] = useState(0);
  const [bubbleVisible, setBubbleVisible] = useState(false);

  // Pointer tracking: eyes + head tilt, and "notice" when the pointer gets close
  useEffect(() => {
    let noticed = false;
    const onMove = (e) => {
      const root = rootRef.current;
      const eyes = eyesRef.current;
      if (!root || !eyes) return;
      const r = eyes.getBoundingClientRect();
      const dx = e.clientX - (r.left + r.width / 2);
      const dy = e.clientY - (r.top + r.height / 2);
      const dist = Math.max(Math.hypot(dx, dy), 1);
      const k = Math.min(dist, 220) / 220;
      eyes.style.transform = `translate(${(dx / dist) * 5 * k}px, ${(dy / dist) * 3.5 * k}px)`;
      const tilt = Math.max(-12, Math.min(12, dx / 25));
      root.style.setProperty('--tilt', `${tilt}deg`);
      if (dist < 170 && !noticed && !hoverRef.current) {
        noticed = true;
        setAct('jump');
      } else if (dist > 260) {
        noticed = false;
      }
    };
    window.addEventListener('pointermove', onMove);
    return () => window.removeEventListener('pointermove', onMove);
  }, []);

  // Idle behaviour loop
  useEffect(() => {
    let timer;
    let alive = true;
    const next = () => {
      if (!alive) return;
      if (hoverRef.current) {
        timer = setTimeout(next, 800);
        return;
      }
      const [name, ms] = ACTIONS[Math.floor(Math.random() * ACTIONS.length)];
      setAct(name);
      timer = setTimeout(() => {
        if (!hoverRef.current) setAct('idle');
        timer = setTimeout(next, 1200 + Math.random() * 1800);
      }, ms);
    };
    timer = setTimeout(next, 600);
    return () => {
      alive = false;
      clearTimeout(timer);
    };
  }, []);

  // Greeting bubble
  useEffect(() => {
    const first = setTimeout(() => setBubbleVisible(true), 1000);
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

  const current = hover ? 'cheer' : act;
  const happy = HAPPY.has(current);

  return (
    <div ref={rootRef} className="fixed z-50 right-3 bottom-3 sm:right-5 sm:bottom-5 flex flex-col items-end">
      <style>{`
        .rb { --tilt: 0deg; }
        @keyframes chroma-float { 0%,100% { transform: translateY(0) } 50% { transform: translateY(-8px) } }
        @keyframes chroma-blink { 0%,92%,100% { transform: scaleY(1) } 95% { transform: scaleY(0.1) } }
        @keyframes chroma-ping { 0% { transform: scale(0.9); opacity: .55 } 100% { transform: scale(1.5); opacity: 0 } }
        @keyframes chroma-antenna { 0%,100% { opacity: 1 } 50% { opacity: .4 } }
        @keyframes chroma-shadow { 0%,100% { transform: scaleX(1); opacity: .28 } 50% { transform: scaleX(.75); opacity: .14 } }
        @keyframes chroma-pop { from { opacity: 0; transform: translateY(6px) scale(.95) } to { opacity: 1; transform: none } }

        @keyframes rb-armR-wave { 0%,100% { transform: rotate(0) } 12% { transform: rotate(-140deg) } 28% { transform: rotate(-110deg) } 44% { transform: rotate(-150deg) } 60% { transform: rotate(-110deg) } 76% { transform: rotate(-150deg) } 90% { transform: rotate(-120deg) } }
        @keyframes rb-armR-cheer { 0%,100% { transform: rotate(-150deg) } 50% { transform: rotate(-170deg) } }
        @keyframes rb-armL-cheer { 0%,100% { transform: rotate(150deg) } 50% { transform: rotate(170deg) } }
        @keyframes rb-armR-dance { 0%,100% { transform: rotate(-40deg) } 25% { transform: rotate(-150deg) } 50% { transform: rotate(-40deg) } 75% { transform: rotate(-20deg) } }
        @keyframes rb-armL-dance { 0%,100% { transform: rotate(40deg) } 25% { transform: rotate(20deg) } 50% { transform: rotate(40deg) } 75% { transform: rotate(150deg) } }
        @keyframes rb-armR-jump { 0%,100% { transform: rotate(0) } 35%,60% { transform: rotate(-150deg) } }
        @keyframes rb-armL-jump { 0%,100% { transform: rotate(0) } 35%,60% { transform: rotate(150deg) } }
        @keyframes rb-jump { 0% { transform: translateY(0) scale(1,1) } 12% { transform: translateY(0) scale(1.08,.88) } 40% { transform: translateY(-30px) scale(.94,1.08) } 62% { transform: translateY(0) scale(1.08,.88) } 72% { transform: translateY(-10px) scale(1,1) } 85%,100% { transform: translateY(0) scale(1,1) } }
        @keyframes rb-dance { 0%,100% { transform: rotate(0) translateY(0) } 12% { transform: rotate(-9deg) translateY(-5px) } 25% { transform: rotate(0) translateY(0) } 37% { transform: rotate(9deg) translateY(-5px) } 50% { transform: rotate(0) translateY(0) } 62% { transform: rotate(-9deg) translateY(-5px) } 75% { transform: rotate(0) translateY(0) } 87% { transform: rotate(9deg) translateY(-5px) } }
        @keyframes rb-spin { 0% { transform: perspective(300px) rotateY(0) translateY(0) } 40% { transform: perspective(300px) rotateY(200deg) translateY(-18px) } 100% { transform: perspective(300px) rotateY(360deg) translateY(0) } }
        @keyframes rb-look { 0%,100% { transform: rotate(0) } 20% { transform: rotate(-16deg) } 45% { transform: rotate(-16deg) } 60% { transform: rotate(16deg) } 85% { transform: rotate(16deg) } }
        @keyframes rb-cheerhop { 0%,100% { transform: translateY(0) } 50% { transform: translateY(-6px) } }

        .rb-float { animation: chroma-float 3.2s ease-in-out infinite; }
        .rb-blink { transform-origin: center; transform-box: fill-box; animation: chroma-blink 4.5s infinite; }
        .rb-ping { animation: chroma-ping 2.4s ease-out infinite; }
        .rb-antenna { animation: chroma-antenna 1.4s ease-in-out infinite; }
        .rb-shadow { transform-origin: center; animation: chroma-shadow 3.2s ease-in-out infinite; }
        .rb-bubble { animation: chroma-pop .3s ease-out both; }

        .rb-head { transform: rotate(var(--tilt)); transform-origin: 48px 74px; transform-box: view-box; transition: transform .18s ease-out; }
        .rb-armR { transform-origin: 69px 80px; transform-box: view-box; }
        .rb-armL { transform-origin: 27px 80px; transform-box: view-box; }
        .rb-whole { transform-origin: 48px 98px; transform-box: view-box; }

        [data-act="wave"] .rb-armR { animation: rb-armR-wave 2.4s ease-in-out 1 both; }
        [data-act="jump"] .rb-act { animation: rb-jump 1.2s ease-out 1; }
        [data-act="jump"] .rb-armR { animation: rb-armR-jump 1.2s ease-in-out 1; }
        [data-act="jump"] .rb-armL { animation: rb-armL-jump 1.2s ease-in-out 1; }
        [data-act="dance"] .rb-whole { animation: rb-dance 2.4s ease-in-out 1; }
        [data-act="dance"] .rb-armR { animation: rb-armR-dance 1.2s ease-in-out 2; }
        [data-act="dance"] .rb-armL { animation: rb-armL-dance 1.2s ease-in-out 2; }
        [data-act="spin"] .rb-act { animation: rb-spin 1.1s ease-in-out 1; }
        [data-act="look"] .rb-head { animation: rb-look 2.3s ease-in-out 1; }
        [data-act="cheer"] .rb-armR { animation: rb-armR-cheer .5s ease-in-out infinite; }
        [data-act="cheer"] .rb-armL { animation: rb-armL-cheer .5s ease-in-out infinite; }
        [data-act="cheer"] .rb-act { animation: rb-cheerhop .5s ease-in-out infinite; }

        .rb-eyes-happy { display: none; }
        [data-happy="1"] .rb-eyes-open { display: none; }
        [data-happy="1"] .rb-eyes-happy { display: inline; }

        
        }
      `}</style>

      {bubbleVisible && (
        <div className="rb-bubble mb-2 mr-2 max-w-[200px] rounded-2xl rounded-br-sm bg-white px-3.5 py-2 text-xs font-semibold text-slate-800 shadow-lg ring-1 ring-slate-200">
          {hover ? "Let's go! Tap me 🎉" : GREETINGS[greetIndex]}
        </div>
      )}

      <button
        type="button"
        onClick={onOpen}
        onPointerEnter={() => {
          hoverRef.current = true;
          setHover(true);
        }}
        onPointerLeave={() => {
          hoverRef.current = false;
          setHover(false);
        }}
        aria-label="Open CHROMA chat assistant"
        title="Chat with CHROMA"
        data-robot
        data-act={current}
        data-happy={happy ? '1' : '0'}
        className="rb group relative block h-[108px] w-[96px] cursor-pointer bg-transparent focus:outline-none focus-visible:ring-4 focus-visible:ring-indigo-300 rounded-3xl active:scale-95 transition-transform"
      >
        <span className="pointer-events-none absolute inset-0 flex items-center justify-center pb-3">
          <span className="rb-ping block h-16 w-16 rounded-full bg-fuchsia-500/40" />
        </span>

        <span className="rb-float absolute inset-0 block">
          <span className="rb-act block h-full w-full">
            <svg viewBox="0 0 96 104" className="h-full w-full overflow-visible drop-shadow-xl" aria-hidden="true">
              <defs>
                <linearGradient id="rbBody" x1="0" y1="0" x2="1" y2="1">
                  <stop offset="0" stopColor="#4338ca" />
                  <stop offset="0.55" stopColor="#7e22ce" />
                  <stop offset="1" stopColor="#c026d3" />
                </linearGradient>
                <linearGradient id="rbFace" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0" stopColor="#0f172a" />
                  <stop offset="1" stopColor="#1e1b4b" />
                </linearGradient>
              </defs>

              <g className="rb-whole">
                {/* body */}
                <rect x="30" y="74" width="36" height="22" rx="10" fill="url(#rbBody)" />
                <circle cx="48" cy="85" r="4" fill="#67e8f9" opacity="0.9" />

                {/* head group (tilts) */}
                <g className="rb-head">
                  <line x1="48" y1="14" x2="48" y2="24" stroke="#a5b4fc" strokeWidth="3" strokeLinecap="round" />
                  <circle className="rb-antenna" cx="48" cy="10" r="4.5" fill="#67e8f9" />
                  <rect x="11" y="42" width="7" height="16" rx="3.5" fill="#a5b4fc" />
                  <rect x="78" y="42" width="7" height="16" rx="3.5" fill="#a5b4fc" />
                  <rect x="16" y="24" width="64" height="48" rx="18" fill="url(#rbBody)" />
                  <rect x="16" y="24" width="64" height="48" rx="18" fill="none" stroke="#ffffff" strokeOpacity="0.35" strokeWidth="1.5" />
                  <rect x="23" y="31" width="50" height="33" rx="12" fill="url(#rbFace)" />

                  <g ref={eyesRef} style={{ transition: 'transform 0.08s linear' }}>
                    <g className="rb-eyes-open">
                      <g className="rb-blink">
                        <ellipse cx="38" cy="45" rx="5" ry="6" fill="#67e8f9" />
                        <ellipse cx="58" cy="45" rx="5" ry="6" fill="#67e8f9" />
                        <circle cx="39.5" cy="43" r="1.6" fill="#ffffff" />
                        <circle cx="59.5" cy="43" r="1.6" fill="#ffffff" />
                      </g>
                    </g>
                    <g className="rb-eyes-happy" fill="none" stroke="#67e8f9" strokeWidth="3.2" strokeLinecap="round">
                      <path d="M32.5 48 Q38 38.5 43.5 48" />
                      <path d="M52.5 48 Q58 38.5 63.5 48" />
                    </g>
                  </g>

                  {happy ? (
                    <path d="M38 54 Q48 66 58 54 Z" fill="#67e8f9" />
                  ) : (
                    <path d="M40 55 Q48 61 56 55" fill="none" stroke="#67e8f9" strokeWidth="2.5" strokeLinecap="round" />
                  )}
                  <circle cx="30" cy="54" r="3" fill="#f0abfc" opacity="0.6" />
                  <circle cx="66" cy="54" r="3" fill="#f0abfc" opacity="0.6" />
                </g>
                {/* arms in front so raised hands stay visible */}
                <g className="rb-armL">
                  <rect x="23.5" y="77" width="7" height="19" rx="3.5" fill="#a5b4fc" />
                  <circle cx="27" cy="97" r="4.8" fill="#e0e7ff" />
                </g>
                <g className="rb-armR">
                  <rect x="65.5" y="77" width="7" height="19" rx="3.5" fill="#a5b4fc" />
                  <circle cx="69" cy="97" r="4.8" fill="#e0e7ff" />
                </g>

              </g>
            </svg>
          </span>
        </span>

        <span className="rb-shadow pointer-events-none absolute bottom-0 left-1/2 h-2 w-12 -translate-x-1/2 rounded-full bg-slate-900/40 blur-[2px]" />
      </button>
    </div>
  );
}
