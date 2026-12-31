import React, { useEffect, useRef, useState } from 'react';

export default function Progress({ logs, timeLimit }) {
  const [elapsed, setElapsed] = useState(0);
  const box = useRef(null);
  useEffect(() => {
    const timer = setInterval(() => setElapsed((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, []);
  useEffect(() => { box.current.scrollTop = box.current.scrollHeight; }, [logs]);

  return (
    <div className="panel" role="status">
      <h2>Planning routes</h2>
      <p className="muted">
        {elapsed}s elapsed. The search can use up to {timeLimit}s, plus time to fetch road distances.
      </p>
      <progress />
      <div className="log" ref={box} role="log">
        {logs.length ? logs.map((line, i) => <div key={i}>{line}</div>) : 'Sending the problem…'}
      </div>
    </div>
  );
}
