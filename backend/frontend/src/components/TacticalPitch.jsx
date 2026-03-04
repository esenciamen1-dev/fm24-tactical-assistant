import React from 'react';

const LAYOUTS = {
  '4-3-3': [
    { x: 50, y: 88, pos: 'GK' },
    { x: 14, y: 70, pos: 'LB' }, { x: 35, y: 70, pos: 'CB' }, { x: 65, y: 70, pos: 'CB' }, { x: 86, y: 70, pos: 'RB' },
    { x: 25, y: 50, pos: 'CM' }, { x: 50, y: 46, pos: 'CM' }, { x: 75, y: 50, pos: 'CM' },
    { x: 14, y: 26, pos: 'LW' }, { x: 50, y: 20, pos: 'ST' }, { x: 86, y: 26, pos: 'RW' }
  ],
  '4-2-3-1': [
    { x: 50, y: 88, pos: 'GK' },
    { x: 14, y: 72, pos: 'LB' }, { x: 35, y: 72, pos: 'CB' }, { x: 65, y: 72, pos: 'CB' }, { x: 86, y: 72, pos: 'RB' },
    { x: 33, y: 56, pos: 'DM' }, { x: 67, y: 56, pos: 'DM' },
    { x: 14, y: 38, pos: 'LM' }, { x: 50, y: 35, pos: 'AM' }, { x: 86, y: 38, pos: 'RM' },
    { x: 50, y: 17, pos: 'ST' }
  ],
  '4-4-2': [
    { x: 50, y: 88, pos: 'GK' },
    { x: 14, y: 70, pos: 'LB' }, { x: 35, y: 70, pos: 'CB' }, { x: 65, y: 70, pos: 'CB' }, { x: 86, y: 70, pos: 'RB' },
    { x: 14, y: 48, pos: 'LM' }, { x: 35, y: 48, pos: 'CM' }, { x: 65, y: 48, pos: 'CM' }, { x: 86, y: 48, pos: 'RM' },
    { x: 35, y: 22, pos: 'ST' }, { x: 65, y: 22, pos: 'ST' }
  ],
  '3-5-2': [
    { x: 50, y: 88, pos: 'GK' },
    { x: 25, y: 70, pos: 'CB' }, { x: 50, y: 70, pos: 'CB' }, { x: 75, y: 70, pos: 'CB' },
    { x: 10, y: 50, pos: 'LWB' }, { x: 30, y: 50, pos: 'CM' }, { x: 50, y: 46, pos: 'CM' }, { x: 70, y: 50, pos: 'CM' }, { x: 90, y: 50, pos: 'RWB' },
    { x: 35, y: 22, pos: 'ST' }, { x: 65, y: 22, pos: 'ST' }
  ],
};

function getLayout(formation) {
  if (LAYOUTS[formation]) return LAYOUTS[formation];
  const key = Object.keys(LAYOUTS).find(k => formation?.startsWith(k.split('-')[0]));
  return LAYOUTS[key] || LAYOUTS['4-3-3'];
}

export default function TacticalPitch({ formation = '4-3-3', players = [] }) {
  const positions = getLayout(formation);
  return (
    <div className="pitch-wrapper">
      <svg viewBox="0 0 100 100" className="pitch-svg">
        {[0,1,2,3,4,5,6,7,8,9].map(i => (
          <rect key={i} x="0" y={i*10} width="100" height="10" fill={i%2===0 ? "#2a6228" : "#276025"} />
        ))}
        <rect x="1" y="1" width="98" height="98" fill="none" stroke="rgba(255,255,255,0.5)" strokeWidth="0.4"/>
        <line x1="1" y1="50" x2="99" y2="50" stroke="rgba(255,255,255,0.5)" strokeWidth="0.4"/>
        <circle cx="50" cy="50" r="12" fill="none" stroke="rgba(255,255,255,0.5)" strokeWidth="0.4"/>
        <circle cx="50" cy="50" r="0.8" fill="rgba(255,255,255,0.5)"/>
        <rect x="22" y="1" width="56" height="17" fill="none" stroke="rgba(255,255,255,0.5)" strokeWidth="0.4"/>
        <rect x="22" y="82" width="56" height="17" fill="none" stroke="rgba(255,255,255,0.5)" strokeWidth="0.4"/>
        <rect x="34" y="1" width="32" height="7" fill="none" stroke="rgba(255,255,255,0.5)" strokeWidth="0.4"/>
        <rect x="34" y="92" width="32" height="7" fill="none" stroke="rgba(255,255,255,0.5)" strokeWidth="0.4"/>
        {positions.map((p, i) => {
          const player = players[i];
          const shortName = player?.name ? player.name.split(' ').pop() : p.pos;
          return (
            <g key={i}>
              <circle cx={p.x} cy={p.y} r="5" fill="#1a56db" stroke="white" strokeWidth="0.7"/>
              <text x={p.x} y={p.y + 0.8} textAnchor="middle" dominantBaseline="middle"
                fontSize="3" fill="white" fontWeight="bold">{p.pos}</text>
              <text x={p.x} y={p.y + 8} textAnchor="middle"
                fontSize="2.4" fill="rgba(255,255,255,0.9)" fontWeight="500">{shortName}</text>
            </g>
          );
        })}
      </svg>
      <div className="formation-label">{formation}</div>
    </div>
  );
}
