'use client';

import { useState, useEffect, useCallback } from 'react';
import dynamic from 'next/dynamic';

// Dynamically import map to avoid SSR issues with Leaflet
const MapView = dynamic(() => import('./MapView'), { ssr: false });

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function Dashboard() {
  const [summary, setSummary] = useState(null);
  const [hotspots, setHotspots] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [forecasts, setForecasts] = useState({});
  const [sensors, setSensors] = useState([]);
  const [reports, setReports] = useState([]);
  const [expandedAlert, setExpandedAlert] = useState(null);
  const [nlQuery, setNlQuery] = useState('');
  const [nlAnswer, setNlAnswer] = useState('');
  const [nlLoading, setNlLoading] = useState(false);
  const [forecastHours, setForecastHours] = useState(6);

  const fetchData = useCallback(async () => {
    try {
      const [sumRes, hsRes, altRes, fcRes, senRes, repRes] = await Promise.all([
        fetch(`${API}/summary`).then(r => r.json()).catch(() => null),
        fetch(`${API}/hotspots`).then(r => r.json()).catch(() => ({ hotspots: [] })),
        fetch(`${API}/alerts`).then(r => r.json()).catch(() => ({ alerts: [] })),
        fetch(`${API}/forecast`).then(r => r.json()).catch(() => ({ forecasts: {} })),
        fetch(`${API}/sensors`).then(r => r.json()).catch(() => ({ sensors: [] })),
        fetch(`${API}/reports`).then(r => r.json()).catch(() => ({ reports: [] })),
      ]);
      if (sumRes) setSummary(sumRes);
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
    const interval = setInterval(fetchData, 30000); // Refresh every 30s
    return () => clearInterval(interval);
  }, [fetchData]);

  const handleNlQuery = async () => {
    const queryToUse = nlQuery.trim() || 'Which wards have construction dust this week?';
    setNlLoading(true);
    try {
      const res = await fetch(`${API}/ask`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: queryToUse }),
      });
      const data = await res.json();
      setNlAnswer(data.answer || 'No answer available.');
    } catch {
      setNlAnswer('Error connecting to server.');
    }
    setNlLoading(false);
  };

  const aqiColor = (category) => {
    const map = {
      'GOOD': 'var(--aqi-good)', 'SATISFACTORY': 'var(--aqi-satisfactory)',
      'MODERATE': 'var(--aqi-moderate)', 'POOR': 'var(--aqi-poor)',
      'VERY POOR': 'var(--aqi-very-poor)', 'SEVERE': 'var(--aqi-severe)',
    };
    return map[category] || 'var(--gray-400)';
  };

  const forecastMeta = forecasts._meta;

  return (
    <>
      {/* Split Gauge — THE hero metric */}
      {summary && (
        <div className="split-gauge">
          <div className="split-gauge-left">
            <div className="gauge-label">CPCB City Average</div>
            <div className="gauge-value" style={{ color: aqiColor(summary.cpcb_city_average.category) }}>
              {summary.cpcb_city_average.pm25}
              <span style={{ fontSize: '0.9rem', fontWeight: 500 }}> µg/m³</span>
            </div>
            <div className="gauge-category">{summary.cpcb_city_average.category}</div>
          </div>
          <div className="gauge-vs">VS</div>
          <div className={`split-gauge-right ${summary.street_level_max.category === 'SEVERE' ? 'severe' : ''}`}>
            <div className="gauge-label">Street-Level Max</div>
            <div className="gauge-value">
              {summary.street_level_max.pm25}
              <span style={{ fontSize: '0.9rem', fontWeight: 500 }}> µg/m³</span>
            </div>
            <div className="gauge-category">{summary.street_level_max.category}</div>
            <div className="gauge-location">
              📍 {summary.street_level_max.location}
            </div>
          </div>
        </div>
      )}

      <div className="dashboard">
        {/* Map */}
        <div className="map-container">
          <MapView
            hotspots={hotspots}
            sensors={sensors}
            reports={reports}
            forecastHours={forecastHours}
          />
          <div className="forecast-slider">
            <span>Now</span>
            <input
              type="range"
              min={0}
              max={24}
              step={6}
              value={forecastHours}
              onChange={(e) => setForecastHours(Number(e.target.value))}
            />
            <span>+{forecastHours}h</span>
          </div>
        </div>

        {/* Sidebar */}
        <div className="sidebar">
          {/* Dispatch Queue */}
          <div className="card">
            <div className="card-header">
              <span>🚨 Dispatch Queue ({alerts.length})</span>
            </div>
            {alerts.map((alert, i) => (
              <div key={alert.id}>
                <div
                  className="dispatch-item"
                  onClick={() => setExpandedAlert(expandedAlert === i ? null : i)}
                >
                  <div className="dispatch-header">
                    <span className={`urgency-badge ${alert.urgency.toLowerCase()}`}>
                      {alert.urgency}
                    </span>
                    <span className="dispatch-ward">
                      {alert.ward_name} <span style={{ color: 'var(--gray-400)', fontWeight: 400, fontSize: '0.78rem' }}>({alert.ward_name_hi})</span>
                    </span>
                  </div>
                  <div className="dispatch-action">
                    {actionIcon(alert.action)} {actionLabel(alert.action)}
                  </div>
                  <div className="dispatch-evidence">
                    {alert.pollution_type.replace(/_/g, ' ')} · Severity {alert.severity}/5 ·
                    Detected by: {alert.detected_by.join(', ')}
                    {alert.no_citizen_reports && (
                      <span style={{ color: 'var(--saffron)', fontWeight: 600 }}>
                        {' '}· 📡 No citizen reports — caught by sensors+satellite
                      </span>
                    )}
                  </div>
                  {alert.schedule_note && (
                    <div className="dispatch-schedule">{alert.schedule_note}</div>
                  )}
                  {alert.forecast_warning && (
                    <div className="dispatch-schedule" style={{ borderColor: '#d32f2f', color: '#d32f2f' }}>
                      {alert.forecast_warning}
                    </div>
                  )}
                </div>

                {/* Expanded evidence trace */}
                {expandedAlert === i && (
                  <div className="evidence-trace">
                    <strong>Evidence Trace:</strong>
                    <p style={{ marginTop: 6, lineHeight: 1.5 }}>{alert.evidence_summary}</p>
                    <p style={{ marginTop: 8, fontStyle: 'italic', color: 'var(--gray-500)' }}>
                      {alert.pm_reduction_rationale}
                    </p>
                  </div>
                )}
              </div>
            ))}
          </div>

          {/* Hotspot Cards */}
          <div className="card">
            <div className="card-header">
              <span>🔥 Active Hotspots ({hotspots.length})</span>
            </div>
            {hotspots.map((hs) => (
              <div key={hs.id} className="dispatch-item">
                <div className="dispatch-header">
                  <span className={`urgency-badge ${hs.status === 'CONFIRMED' ? 'critical' : 'medium'}`}>
                    {hs.status}
                  </span>
                  <span className="dispatch-ward">{hs.ward_name}</span>
                </div>
                <div className="dispatch-action">
                  {hs.pollution_type.replace(/_/g, ' ')} · Fusion {hs.fusion_score} · Signals: {hs.detected_by.join('+')}
                </div>
                {hs.no_citizen_reports && (
                  <div className="dispatch-schedule">
                    📡 Invisible pollution — zero citizen reports, caught by {hs.detected_by.join(' + ')} only
                  </div>
                )}
              </div>
            ))}
          </div>

          {/* Ask the City */}
          <div className="card">
            <div className="card-header">
              <span>💬 Ask the City</span>
            </div>
            <div className="nl-query-box">
              <div className="nl-query-input">
                <input
                  type="text"
                  placeholder="Which wards have construction dust this week?"
                  value={nlQuery}
                  onChange={(e) => setNlQuery(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleNlQuery()}
                />
                <button onClick={handleNlQuery} disabled={nlLoading}>
                  {nlLoading ? <span className="loading-spinner" /> : 'Ask'}
                </button>
              </div>
              {nlAnswer && <div className="nl-answer">{nlAnswer}</div>}
            </div>
          </div>

          {/* Forecast Ablation */}
          {forecastMeta && (
            <div className="card">
              <div className="card-header">📊 Forecast Performance</div>
              <div className="card-body">
                <table className="ablation-table">
                  <thead>
                    <tr><th>Method</th><th>MAE (µg/m³)</th></tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td>Persistence (tomorrow=today)</td>
                      <td>{forecastMeta.avg_persistence_mae}</td>
                    </tr>
                    <tr style={{ fontWeight: 600 }}>
                      <td>{forecastMeta.method}</td>
                      <td style={{ color: 'var(--aqi-good)' }}>{forecastMeta.avg_mae}</td>
                    </tr>
                  </tbody>
                </table>
                <div className="forecast-meta" style={{ marginTop: 8 }}>
                  Train: days {forecastMeta.train_days} · Test: days {forecastMeta.test_days}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </>
  );
}

function actionIcon(action) {
  const map = {
    water_mist_cannon: '💧',
    cleanup_crew: '🧹',
    inspection_team: '🔍',
    traffic_diversion: '🚦',
  };
  return map[action] || '📋';
}

function actionLabel(action) {
  const map = {
    water_mist_cannon: 'Deploy Water Mist Cannon',
    cleanup_crew: 'Send Cleanup Crew',
    inspection_team: 'Schedule Inspection',
    traffic_diversion: 'Activate Traffic Diversion',
  };
  return map[action] || action;
}
