'use client';

import { useEffect, useRef, useState } from 'react';

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// City center coordinates
const CENTER = [25.450, 83.050];
const ZOOM = 14;

export default function MapView({ hotspots = [], sensors = [], reports = [], forecastHours = 6 }) {
  const mapRef = useRef(null);
  const mapInstance = useRef(null);
  const layersRef = useRef({});
  const [layers, setLayers] = useState({
    sensors: true,
    reports: true,
    hotspots: true,
    satellite: false,
  });

  useEffect(() => {
    if (typeof window === 'undefined') return;

    const L = require('leaflet');

    if (mapInstance.current) return;

    // Fix Leaflet default icon paths
    delete L.Icon.Default.prototype._getIconUrl;
    L.Icon.Default.mergeOptions({
      iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
      iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
      shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
    });

    const map = L.map(mapRef.current, {
      center: CENTER,
      zoom: ZOOM,
      zoomControl: true,
    });

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '© OpenStreetMap contributors',
      maxZoom: 18,
    }).addTo(map);

    mapInstance.current = map;

    return () => {
      if (mapInstance.current) {
        mapInstance.current.remove();
        mapInstance.current = null;
      }
    };
  }, []);

  // Update layers when data changes
  useEffect(() => {
    if (!mapInstance.current || typeof window === 'undefined') return;

    const L = require('leaflet');
    const map = mapInstance.current;

    // Clear existing layers
    Object.values(layersRef.current).forEach(layer => {
      if (map.hasLayer(layer)) map.removeLayer(layer);
    });
    layersRef.current = {};

    // Sensor markers
    if (layers.sensors && sensors.length) {
      const sensorGroup = L.layerGroup();
      sensors.forEach(s => {
        const isCPCB = s.type === 'cpcb_official';
        const isDrift = s.role === 'drift';
        const isHotspot = s.role?.startsWith('hotspot_');

        let color = '#1976d2';
        if (isCPCB) color = '#4caf50';
        if (isDrift) color = '#9c27b0';
        if (isHotspot) color = '#ff5722';

        const marker = L.circleMarker([s.lat, s.lng], {
          radius: isCPCB ? 10 : 7,
          fillColor: color,
          color: '#fff',
          weight: 2,
          fillOpacity: 0.85,
        });

        marker.bindPopup(`
          <div style="font-family: Inter, sans-serif; min-width: 160px;">
            <strong>${s.name}</strong><br/>
            <span style="font-size: 0.8em; color: #666;">
              ${s.type === 'cpcb_official' ? '🏛️ CPCB Official' : '📡 Low-cost sensor'}<br/>
              Ward: ${s.ward}
              ${isDrift ? '<br/><span style="color: #9c27b0; font-weight: 600;">⚠️ EQUIPMENT FAULT DETECTED</span>' : ''}
            </span>
          </div>
        `);

        sensorGroup.addLayer(marker);
      });
      sensorGroup.addTo(map);
      layersRef.current.sensors = sensorGroup;
    }

    // Citizen report markers
    if (layers.reports && reports.length) {
      const reportGroup = L.layerGroup();
      const reportSample = reports.slice(0, 150); // Limit for performance

      reportSample.forEach(r => {
        if (!r.lat || !r.lng) return;

        const cls = r.classification || {};
        const sourceType = cls.source_type || r.ground_truth || 'unknown';
        const severity = cls.severity || 3;

        const colorMap = {
          garbage_burning: '#ff5722',
          construction_dust: '#795548',
          industrial_smoke: '#607d8b',
          vehicular: '#ff9800',
          fog_or_cloud: '#90caf9',
          not_pollution: '#bdbdbd',
        };

        const marker = L.circleMarker([r.lat, r.lng], {
          radius: 4,
          fillColor: colorMap[sourceType] || '#ffd600',
          color: 'rgba(255,255,255,0.5)',
          weight: 1,
          fillOpacity: 0.7,
        });

        const text = (r.text || '').substring(0, 100);
        marker.bindPopup(`
          <div style="font-family: Inter, sans-serif; max-width: 200px;">
            <strong>${sourceType.replace(/_/g, ' ')}</strong>
            <span style="color: #ff5722;"> (${severity}/5)</span><br/>
            <span style="font-size: 0.8em; color: #666;">${text}</span>
            ${r.image ? `<br/><img src="${API}/static/images/${r.image}" style="width:100%;margin-top:6px;border-radius:4px;"/>` : ''}
          </div>
        `);

        reportGroup.addLayer(marker);
      });
      reportGroup.addTo(map);
      layersRef.current.reports = reportGroup;
    }

    // Hotspot markers (pulsing)
    if (layers.hotspots && hotspots.length) {
      const hotspotGroup = L.layerGroup();
      hotspots.forEach(hs => {
        const [lat, lng] = hs.centroid;
        const radius = hs.status === 'CONFIRMED' ? 400 : 250;
        const color = hs.status === 'CONFIRMED' ? '#ff1744' : '#ff9100';

        // Pulsing circle
        const circle = L.circle([lat, lng], {
          radius: radius,
          fillColor: color,
          fillOpacity: 0.2,
          color: color,
          weight: 2,
          dashArray: hs.status === 'CANDIDATE' ? '8,4' : null,
          className: 'hotspot-pulse-circle',
        });

        const signals = hs.detected_by.join(' + ');
        const noReports = hs.no_citizen_reports
          ? '<br/><span style="color: #ff6b00; font-weight: 600;">📡 Detected WITHOUT citizen reports</span>'
          : '';

        circle.bindPopup(`
          <div style="font-family: Inter, sans-serif; min-width: 200px;">
            <strong style="font-size: 1.1em;">${hs.status}: ${hs.ward_name}</strong>
            <span style="font-size: 0.85em;"> (${hs.ward_name_hi})</span><br/>
            <span style="font-size: 0.85em;">
              Type: ${hs.pollution_type.replace(/_/g, ' ')}<br/>
              Severity: ${hs.severity}/5 · Fusion: ${hs.fusion_score}<br/>
              Signals: ${signals}
              ${noReports}
            </span>
          </div>
        `);

        hotspotGroup.addLayer(circle);
      });
      hotspotGroup.addTo(map);
      layersRef.current.hotspots = hotspotGroup;
    }

    // Satellite overlay
    if (layers.satellite) {
      const bounds = [[25.410, 83.010], [25.490, 83.090]];
      const overlayUrl = `${API}/static/satellite/aod_evening.png`;
      const overlay = L.imageOverlay(overlayUrl, bounds, { opacity: 0.6 });
      overlay.addTo(map);
      layersRef.current.satellite = overlay;
    }

  }, [hotspots, sensors, reports, layers, forecastHours]);

  const toggleLayer = (name) => {
    setLayers(prev => ({ ...prev, [name]: !prev[name] }));
  };

  return (
    <div style={{ position: 'relative', height: '100%' }}>
      <div ref={mapRef} style={{ height: '100%', minHeight: '500px' }} />

      {/* Layer controls */}
      <div className="map-controls">
        {[
          { key: 'sensors', icon: '📡', label: 'Sensors' },
          { key: 'reports', icon: '📱', label: 'Reports' },
          { key: 'hotspots', icon: '🔥', label: 'Hotspots' },
          { key: 'satellite', icon: '🛰️', label: 'Satellite AOD' },
        ].map(({ key, icon, label }) => (
          <div
            key={key}
            className={`layer-toggle ${layers[key] ? 'active' : ''}`}
            onClick={() => toggleLayer(key)}
          >
            {icon} {label}
          </div>
        ))}
      </div>
    </div>
  );
}
