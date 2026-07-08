'use client';

import { useState, useEffect, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import { AnimatePresence, motion } from 'framer-motion';
import DeckMap from './components/DeckMap';

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function CommandPage() {
  const router = useRouter();
  
  // Data State
  const [hotspots, setHotspots] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [forecasts, setForecasts] = useState({});
  const [sensors, setSensors] = useState([]);
  const [reports, setReports] = useState([]);
  
  // UI State
  const [forecastHours, setForecastHours] = useState(0);
  const [layers, setLayers] = useState({
    sensors: true,
    reports: true,
    hotspots: true,
    satellite: false
  });
  const [activePanel, setActivePanel] = useState('dispatch'); // 'dispatch', 'ask'
  const [nlQuery, setNlQuery] = useState('');
  const [nlAnswer, setNlAnswer] = useState('');
  const [nlLoading, setNlLoading] = useState(false);

  const handleAskCity = async (e) => {
    e.preventDefault();
    if (!nlQuery) return;
    setNlLoading(true);
    try {
      const res = await fetch(`${API}/ask?q=${encodeURIComponent(nlQuery)}`);
      const data = await res.json();
      setNlAnswer(data.answer || 'No response.');
    } catch (err) {
      setNlAnswer('Error connecting to backend.');
    }
    setNlLoading(false);
  };

  const fetchData = useCallback(async () => {
    try {
      const [hsRes, altRes, fcRes, senRes, repRes] = await Promise.all([
        fetch(`${API}/hotspots`).then(r => r.json()).catch(() => ({ hotspots: [] })),
        fetch(`${API}/alerts`).then(r => r.json()).catch(() => ({ alerts: [] })),
        fetch(`${API}/forecast`).then(r => r.json()).catch(() => ({ forecasts: {} })),
        fetch(`${API}/sensors`).then(r => r.json()).catch(() => ({ sensors: [] })),
        fetch(`${API}/reports`).then(r => r.json()).catch(() => ({ reports: [] })),
      ]);
      setHotspots(hsRes.hotspots || []);
      setAlerts(altRes.alerts || []);
      setForecasts(fcRes.forecasts || {});
      setSensors(senRes.sensors || []);
      setReports(repRes.reports || []);
    } catch (err) {
      console.error('Failed to fetch data:', err);
    }
  }, []);

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, [fetchData]);

  const toggleLayer = (layer) => {
    setLayers(prev => ({ ...prev, [layer]: !prev[layer] }));
  };

  return (
    <div style={{ width: '100%', height: '100%', position: 'relative', overflow: 'hidden' }}>
      {/* 3D Map Area */}
      <div style={{ width: '100%', height: '100%', background: '#000' }}>
        <DeckMap 
          hotspots={hotspots}
          sensors={sensors}
          reports={reports}
          forecasts={forecasts}
          forecastHours={forecastHours}
          activeLayers={layers}
        />
      </div>

      {/* Map Controls */}
      <div style={{ position: 'absolute', top: 24, left: 24, display: 'flex', flexDirection: 'column', gap: 8 }}>
        <LayerChip active={layers.sensors} label="Sensors" onClick={() => toggleLayer('sensors')} />
        <LayerChip active={layers.reports} label="Reports" onClick={() => toggleLayer('reports')} />
        <LayerChip active={layers.hotspots} label="Hotspots" onClick={() => toggleLayer('hotspots')} />
        <LayerChip active={layers.satellite} label="Satellite AOD" onClick={() => toggleLayer('satellite')} />
      </div>

      {/* Live Event Ticker */}
      <div style={{ position: 'absolute', top: 24, left: '50%', transform: 'translateX(-50%)', display: 'flex', gap: 12, alignItems: 'center' }}>
        <div className="card" style={{ padding: '8px 16px', background: 'rgba(17,24,39,0.85)', backdropFilter: 'blur(8px)', border: '1px solid var(--line-color)', display: 'flex', alignItems: 'center', gap: 12, borderRadius: 24 }}>
          <div style={{ width: 8, height: 8, borderRadius: 4, background: 'var(--c-severe)', animation: 'pulse 2s infinite' }} />
          <span className="mono" style={{ fontSize: '0.75rem', color: 'var(--text-main)' }}>
            LIVE FEED
          </span>
          <div style={{ width: 1, height: 16, background: 'var(--line-color)' }} />
          <div style={{ overflow: 'hidden', height: 18, width: 280, position: 'relative' }}>
            <motion.div
              animate={{ y: [0, -18, -18, -36, -36, 0] }}
              transition={{ repeat: Infinity, duration: 9, times: [0, 0.1, 0.45, 0.55, 0.9, 1], ease: 'easeInOut' }}
              style={{ position: 'absolute', display: 'flex', flexDirection: 'column', gap: 0 }}
            >
              <span className="mono" style={{ fontSize: '0.75rem', color: 'var(--text-muted)', height: 18, lineHeight: '18px' }}>[16:42] Citizen Report: Garbage Burning</span>
              <span className="mono" style={{ fontSize: '0.75rem', color: 'var(--text-muted)', height: 18, lineHeight: '18px' }}>[16:44] Sensor S-42 Variance Anomaly</span>
              <span className="mono" style={{ fontSize: '0.75rem', color: 'var(--text-muted)', height: 18, lineHeight: '18px' }}>[16:45] Fusion Engine: New Hotspot Canditate</span>
            </motion.div>
          </div>
        </div>
      </div>

      <div style={{ position: 'absolute', bottom: 32, left: '50%', transform: 'translateX(-50%)' }} className="card p-3">
        <div className="flex-row items-center gap-4 mono" style={{ fontSize: '0.85rem' }}>
          <span>Now</span>
          <input 
            type="range" 
            min={0} max={24} step={6} 
            value={forecastHours}
            onChange={e => setForecastHours(Number(e.target.value))}
            style={{ width: 200, accentColor: 'var(--c-accent)' }}
          />
          <span>+{forecastHours}h</span>
        </div>
      </div>

      {/* Right Panel */}
      <AnimatePresence>
        <motion.div 
          initial={{ x: 380 }}
          animate={{ x: 0 }}
          exit={{ x: 380 }}
          transition={{ ease: [0.22, 1, 0.36, 1], duration: 0.3 }}
          className="flex-col gap-4"
          style={{
            position: 'absolute',
            right: 0,
            top: 0,
            width: 380,
            height: '100%',
            background: 'var(--bg-surface)',
            borderLeft: '1px solid var(--line-color)',
            padding: 24,
            overflowY: 'auto'
          }}
        >
          {/* Tabs */}
          <div className="flex-row gap-4" style={{ marginBottom: 16, borderBottom: '1px solid var(--line-color)', paddingBottom: 8 }}>
            <button 
              onClick={() => setActivePanel('dispatch')} 
              style={{ fontWeight: 600, color: activePanel === 'dispatch' ? 'var(--c-accent)' : 'var(--text-muted)' }}
            >
              DISPATCH
            </button>
            <button 
              onClick={() => setActivePanel('forecast')} 
              style={{ fontWeight: 600, color: activePanel === 'forecast' ? 'var(--c-accent)' : 'var(--text-muted)' }}
            >
              FORECAST
            </button>
            <button 
              onClick={() => setActivePanel('ask')} 
              style={{ fontWeight: 600, color: activePanel === 'ask' ? 'var(--c-accent)' : 'var(--text-muted)' }}
            >
              ASK THE CITY
            </button>
          </div>

          {activePanel === 'dispatch' && (
            <>
              <div className="flex-row justify-between items-center" style={{ marginBottom: 16 }}>
                <h3 style={{ fontSize: '0.85rem', textTransform: 'uppercase', color: 'var(--text-muted)' }}>Dispatch Queue</h3>
                <span className="badge-severe chip">{alerts.length} Active</span>
              </div>
              {alerts.map(alert => (
                <div 
                  key={alert.id} 
                  className="card p-4 flex-col gap-2" 
                  style={{ cursor: 'pointer', transition: 'all var(--dur-fast) var(--ease-main)' }}
                  onClick={() => router.push(`/command/hotspot/${alert.hotspot_id}`)}
                >
                  <div className="flex-row justify-between items-center">
                    <span className={`chip ${alert.urgency === 'CRITICAL' ? 'badge-severe' : 'badge-poor'}`}>
                      {alert.urgency}
                    </span>
                    <span className="mono" style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>{alert.ward_name}</span>
                  </div>
                  <div style={{ fontWeight: 500 }}>{alert.action.replace(/_/g, ' ').toUpperCase()}</div>
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                    {alert.evidence_summary}
                  </div>
                </div>
              ))}
            </>
          )}

          {activePanel === 'forecast' && (
            <div className="flex-col gap-4">
              <h3 style={{ fontSize: '0.85rem', textTransform: 'uppercase', color: 'var(--text-muted)' }}>LightGBM Ablation</h3>
              <div className="card p-4 flex-col gap-2">
                <div style={{ color: 'var(--c-accent)', fontWeight: 600 }}>MODEL METRICS (24H)</div>
                <div className="flex-row justify-between mono" style={{ fontSize: '0.85rem' }}>
                  <span>Method:</span>
                  <span style={{ color: 'var(--text-main)' }}>{forecasts._meta?.method || 'Loading...'}</span>
                </div>
                <div className="flex-row justify-between mono" style={{ fontSize: '0.85rem' }}>
                  <span>Train/Test:</span>
                  <span style={{ color: 'var(--text-main)' }}>{forecasts._meta?.train_days}/{forecasts._meta?.test_days}</span>
                </div>
              </div>
              <div className="card p-4 flex-col gap-3">
                <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>Mean Absolute Error (MAE)</div>
                <div className="flex-row justify-between items-center">
                  <span className="mono">Persistence Baseline</span>
                  <span className="mono" style={{ color: 'var(--text-muted)' }}>{forecasts._meta?.avg_persistence_mae} µg/m³</span>
                </div>
                <div className="flex-row justify-between items-center" style={{ borderTop: '1px dashed var(--line-color)', paddingTop: 8 }}>
                  <span className="mono" style={{ color: 'var(--c-accent)' }}>LightGBM Forecast</span>
                  <span className="mono" style={{ color: 'var(--c-good)', fontSize: '1.2rem' }}>{forecasts._meta?.avg_mae} µg/m³</span>
                </div>
              </div>
              <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', lineHeight: 1.5 }}>
                The forecaster uses time-lags, wind vectors, and hotspot recurrence flags to predict PM2.5 spikes. Use the time-slider at the bottom of the map to scrub forward up to 24 hours.
              </div>
            </div>
          )}

          {activePanel === 'ask' && (
            <div className="flex-col gap-4">
              <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                Powered by Gemini 2.5 Flash. Ask natural language questions about the live sensor array and citizen reports.
              </div>
              <form onSubmit={handleAskCity} className="flex-col gap-2">
                <input 
                  value={nlQuery}
                  onChange={e => setNlQuery(e.target.value)}
                  placeholder="e.g. Which ward has the most garbage fires?"
                  className="card p-3"
                  style={{ background: 'var(--bg-main)', border: '1px solid var(--line-color)', color: 'var(--text-main)', width: '100%' }}
                />
                <button type="submit" disabled={nlLoading} className="card p-2" style={{ background: 'var(--c-accent)', color: '#000', fontWeight: 600 }}>
                  {nlLoading ? 'Thinking...' : 'Ask Gemini'}
                </button>
              </form>
              
              {nlAnswer && (
                <div className="card p-4" style={{ background: 'rgba(255,255,255,0.05)', borderLeft: '2px solid var(--c-accent)' }}>
                  <div style={{ fontSize: '0.9rem', lineHeight: 1.5 }}>
                    {nlAnswer}
                  </div>
                </div>
              )}
            </div>
          )}
        </motion.div>
      </AnimatePresence>
    </div>
  );
}

function LayerChip({ active, label, onClick }) {
  return (
    <button 
      onClick={onClick}
      className="card"
      style={{ 
        padding: '8px 16px', 
        background: active ? 'var(--c-accent)' : 'var(--bg-surface)',
        color: active ? '#000' : 'var(--text-main)',
        border: active ? '1px solid var(--c-accent)' : '1px solid var(--line-color)',
        textAlign: 'left',
        fontWeight: 600,
        fontSize: '0.8rem',
        transition: 'all var(--dur-fast) var(--ease-main)'
      }}
    >
      {label}
    </button>
  );
}
