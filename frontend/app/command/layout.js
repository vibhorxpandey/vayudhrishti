'use client';

import { Suspense } from 'react';
import { Layers, Zap, Clock, MessageSquare, Settings } from 'lucide-react';

export default function CommandLayout({ children }) {
  return (
    <div className="flex-col" style={{ width: '100%', height: '100vh', overflow: 'hidden' }}>
      {/* TOP BAR */}
      <div 
        className="flex-row items-center justify-between" 
        style={{ 
          height: 56, 
          padding: '0 24px', 
          background: 'var(--bg-surface)', 
          borderBottom: '1px solid var(--line-color)' 
        }}
      >
        <div className="flex-row items-center gap-3">
          <div style={{ width: 24, height: 24, background: 'var(--c-accent)', borderRadius: '4px' }}></div>
          <span style={{ fontWeight: 600, letterSpacing: '0.02em' }}>VAYUDRISHTI COMMAND</span>
        </div>
        
        {/* Split Gauge Mock for scaffolding */}
        <div className="flex-row items-center gap-4 mono" style={{ fontSize: '0.85rem' }}>
          <span style={{ color: 'var(--c-moderate)' }}>CPCB AVG: 92 MODERATE</span>
          <span style={{ color: 'var(--line-color)' }}>|</span>
          <span style={{ color: 'var(--c-severe)' }}>STREET MAX: 380 SEVERE</span>
        </div>

        <div className="mono" style={{ color: 'var(--c-good)' }}>SYSTEM ONLINE</div>
      </div>

      <div className="flex-row" style={{ flex: 1, height: 'calc(100vh - 56px)' }}>
        {/* LEFT RAIL */}
        <div 
          className="flex-col items-center" 
          style={{ 
            width: 72, 
            background: 'var(--bg-surface)', 
            borderRight: '1px solid var(--line-color)',
            paddingTop: 16,
            gap: 24
          }}
        >
          <NavIcon icon={<Layers />} active />
          <NavIcon icon={<Zap />} />
          <NavIcon icon={<Clock />} />
          <NavIcon icon={<MessageSquare />} />
          <div style={{ flex: 1 }}></div>
          <NavIcon icon={<Settings />} />
        </div>

        {/* MAIN CONTENT AREA */}
        <div style={{ flex: 1, position: 'relative' }}>
          {children}
        </div>
      </div>
    </div>
  );
}

function NavIcon({ icon, active }) {
  return (
    <button 
      style={{ 
        color: active ? 'var(--c-accent)' : 'var(--text-muted)',
        background: active ? 'rgba(245, 158, 11, 0.1)' : 'transparent',
        padding: 12,
        borderRadius: 8
      }}
    >
      {icon}
    </button>
  );
}
