'use client';

import { useState, useEffect } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { ArrowLeft, MapPin, Camera, Activity, Satellite, Send } from 'lucide-react';
import { motion } from 'framer-motion';

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function HotspotDeepDive() {
  const { id } = useParams();
  const router = useRouter();
  const [data, setData] = useState(null);

  useEffect(() => {
    // In a real app we would fetch the specific hotspot by ID.
    // For now we fetch all and find the one.
    fetch(`${API}/hotspots`)
      .then(r => r.json())
      .then(res => {
        const hs = res.hotspots.find(h => h.id === id);
        setData(hs);
      });
  }, [id]);

  if (!data) return <div style={{ padding: 48, color: 'var(--text-muted)' }}>Loading Dossier...</div>;

  const isNoCitizen = data.no_citizen_reports;

  return (
    <div style={{ width: '100%', height: '100%', overflowY: 'auto', background: 'var(--bg-main)' }}>
      {/* Header */}
      <div 
        className="flex-row items-center gap-4" 
        style={{ padding: '24px 48px', borderBottom: '1px solid var(--line-color)', position: 'sticky', top: 0, background: 'var(--bg-main)', zIndex: 10 }}
      >
        <button onClick={() => router.back()} style={{ color: 'var(--text-muted)' }}><ArrowLeft /></button>
        <div className="flex-col">
          <div className="flex-row items-center gap-3">
            <h1 style={{ fontSize: '1.5rem', fontWeight: 600 }}>{data.ward_name}</h1>
            <span className={`chip ${data.status === 'CONFIRMED' ? 'badge-severe' : 'badge-moderate'}`}>
              {data.status}
            </span>
            {isNoCitizen && (
              <span className="chip badge-hazard" style={{ letterSpacing: '0.02em' }}>
                📡 ZERO CITIZEN REPORTS
              </span>
            )}
          </div>
          <span className="mono" style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>
            ID: {data.id} · Type: {data.pollution_type.replace('_', ' ').toUpperCase()} · Fusion Score: {data.fusion_score}
          </span>
        </div>
      </div>

      {/* Dossier Content */}
      <div className="flex-col gap-6" style={{ padding: '48px', maxWidth: 1000, margin: '0 auto' }}>
        
        {/* Evidence Grid */}
        <h2 style={{ fontSize: '1rem', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Evidence Columns</h2>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 24 }}>
          
          {/* Column 1: Citizen */}
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }} className="card p-4 flex-col gap-3">
            <div className="flex-row items-center gap-2"><Camera size={18} /> <strong>Citizen Reports</strong></div>
            {isNoCitizen ? (
              <div style={{ background: 'rgba(255,255,255,0.05)', padding: 16, borderRadius: 8, color: 'var(--text-muted)', fontSize: '0.9rem' }}>
                No community reports filed. Anomaly discovered via secondary sensors.
              </div>
            ) : (
              <div style={{ background: 'var(--line-color)', height: 120, borderRadius: 8, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                [Photo Grid]
              </div>
            )}
          </motion.div>

          {/* Column 2: Sensors */}
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }} className="card p-4 flex-col gap-3">
            <div className="flex-row items-center gap-2"><Activity size={18} /> <strong>Sensor Grid</strong></div>
            <div style={{ background: 'rgba(239, 68, 68, 0.1)', border: '1px solid var(--c-severe)', padding: 16, borderRadius: 8 }}>
              <div className="mono" style={{ color: 'var(--c-severe)', fontSize: '1.2rem', marginBottom: 4 }}>+42% SPIKE</div>
              <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>Rolling MAD Z-score anomaly detected at 02:00.</div>
            </div>
          </motion.div>

          {/* Column 3: Satellite */}
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }} className="card p-4 flex-col gap-3">
            <div className="flex-row items-center gap-2"><Satellite size={18} /> <strong>Satellite AOD</strong></div>
            <div style={{ background: 'var(--line-color)', height: 120, borderRadius: 8, overflow: 'hidden', position: 'relative' }}>
              <div style={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%, -50%)', color: 'var(--text-muted)' }}>[AOD Reveal Slider]</div>
            </div>
          </motion.div>

        </div>

        {/* Action Panel */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.5 }} className="card p-6 flex-row justify-between items-center" style={{ marginTop: 24, background: 'rgba(245, 158, 11, 0.1)', borderColor: 'var(--c-accent)' }}>
          <div className="flex-col gap-2">
            <div style={{ color: 'var(--c-accent)', fontWeight: 600 }}>RECOMMENDED DISPATCH</div>
            <div style={{ fontSize: '1.1rem' }}>Deploy Inspection Team & Water Mist Cannon</div>
            <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>Predicted impact: -45 µg/m³ PM2.5 in next 6 hours.</div>
          </div>
          <button style={{ background: 'var(--c-accent)', color: '#000', padding: '12px 24px', borderRadius: 8, fontWeight: 600, display: 'flex', alignItems: 'center', gap: 8 }}>
            <Send size={18} /> Issue WhatsApp Alert
          </button>
        </motion.div>
      </div>
    </div>
  );
}
