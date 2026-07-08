'use client';

import React, { useMemo } from 'react';
import DeckGL from '@deck.gl/react';
import { Map } from 'react-map-gl/maplibre';
import { ColumnLayer, ScatterplotLayer } from '@deck.gl/layers';
import { HeatmapLayer } from '@deck.gl/aggregation-layers';
import 'maplibre-gl/dist/maplibre-gl.css';

const INITIAL_VIEW_STATE = {
  longitude: 83.05,
  latitude: 25.45,
  zoom: 12.5,
  pitch: 45,
  bearing: -10
};

const MAP_STYLE = 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json';

export default function DeckMap({ hotspots, sensors, reports, forecasts, forecastHours, activeLayers }) {

  const layers = useMemo(() => {
    const active = [];

    // Map forecasted PM2.5 values if forecastHours > 0
    const currentSensors = sensors.map(s => {
      if (forecastHours === 0) return s;
      const wardForecasts = forecasts[s.ward] || forecasts[s.ward_id]; // depending on backend key
      if (!wardForecasts || !wardForecasts.forecast) return s;
      
      const future = wardForecasts.forecast.find(f => f.hours_ahead === forecastHours);
      if (future) {
        return { ...s, pm25: future.predicted_pm25 };
      }
      return s;
    });

    if (activeLayers.sensors && currentSensors.length > 0) {
      active.push(
        new HeatmapLayer({
          id: 'sensors-heatmap',
          data: currentSensors,
          getPosition: d => [d.lng, d.lat],
          getWeight: d => d.pm25,
          radiusPixels: 40,
          intensity: 1.5,
          threshold: 0.1,
          colorRange: [
            [34, 197, 94, 50],   // Good
            [234, 179, 8, 100],  // Moderate
            [249, 115, 22, 150], // Poor
            [239, 68, 68, 200],  // Severe
            [124, 58, 237, 255]  // Hazard
          ]
        })
      );
    }

    if (activeLayers.reports && reports.length > 0) {
      active.push(
        new ScatterplotLayer({
          id: 'reports-layer',
          data: reports,
          getPosition: d => [d.lng, d.lat],
          getFillColor: [245, 158, 11, 200], // Saffron accent
          getRadius: 30,
          radiusScale: 1,
          radiusMinPixels: 4,
          radiusMaxPixels: 10,
          pickable: true
        })
      );
    }

    if (activeLayers.hotspots && hotspots.length > 0) {
      active.push(
        new ColumnLayer({
          id: 'hotspots-column',
          data: hotspots,
          diskResolution: 12,
          radius: 150,
          extruded: true,
          pickable: true,
          elevationScale: 10,
          getPosition: d => d.centroid,
          getFillColor: d => d.status === 'CONFIRMED' ? [239, 68, 68, 220] : [249, 115, 22, 220],
          getElevation: d => d.fusion_score * 100, // Scale for height visual
          transitions: {
            getElevation: { duration: 1000, easing: t => t * (2 - t) }
          }
        })
      );
    }

    return active;
  }, [hotspots, sensors, reports, activeLayers]);

  return (
    <DeckGL
      initialViewState={INITIAL_VIEW_STATE}
      controller={true}
      layers={layers}
      getTooltip={({object}) => {
        if (!object) return null;
        return {
          html: `
            <div style="padding: 4px; display: flex; flex-direction: column; gap: 4px; font-family: var(--font-mono); font-size: 0.8rem;">
              <strong style="color: var(--c-accent); text-transform: uppercase;">
                ${object.name || object.type || 'Data Point'}
              </strong>
              ${object.pm25 ? `<div>PM2.5: <span style="color: var(--text-main); font-weight: 600;">${Math.round(object.pm25)} µg/m³</span></div>` : ''}
              ${object.status ? `<div>Status: <span style="color: ${object.status === 'CONFIRMED' ? 'var(--c-severe)' : 'var(--c-accent)'}">${object.status}</span></div>` : ''}
              ${object.ward_name ? `<div style="color: var(--text-muted)">Ward: ${object.ward_name}</div>` : ''}
            </div>
          `,
          style: {
            backgroundColor: 'var(--bg-surface)',
            border: '1px solid var(--line-color)',
            color: 'var(--text-main)',
            borderRadius: '8px',
            boxShadow: 'var(--shadow-main)',
            zIndex: 999
          }
        };
      }}
    >
      <Map mapStyle={MAP_STYLE} />
    </DeckGL>
  );
}
