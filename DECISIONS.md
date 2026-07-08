# VayuDrishti — Design Decisions Log

> Updated as decisions are made during the build. Newest entries at bottom.

## D1 — Data Format: CSV over Parquet
Sensor readings stored as CSV, not Parquet. Avoids pyarrow dependency for the demo. Backend reads with pandas. Production would use Parquet in BigQuery.

## D2 — Map Library: Leaflet + OSM (primary), Google Maps (documented)
Using Leaflet + OpenStreetMap tiles to avoid Google Maps billing blocks during demo. Google Maps JS API integration is fully documented in README as the production path with code snippets. The architecture is identical — swap one tile provider.

## D3 — Gemini 2.5 Flash for Vision
Best cost/speed ratio for structured output. One call per photo → {source_type, severity, visual_cues, confidence, is_valid}. Batch results cached to data/processed.json to avoid re-burning quota.

## D4 — Grid-Based Fusion over Pure ST-DBSCAN
City divided into ~500m cells. Each cell scored per signal (citizen reports, sensor anomalies, satellite AOD). More robust for demo than pure ST-DBSCAN which can be noise-sensitive with synthetic data. The multi-signal corroboration + evidence trace is the non-negotiable differentiator.

## D5 — Drift Detection: Variance + Trend Heuristic
Rolling 24h variance exceeding 3× the sensor's first-week baseline AND monotonic upward trend over 5+ days → EQUIPMENT FAULT flag. Simple, interpretable, avoids ML overhead.

## D6 — LightGBM Forecaster with Honest Ablation
LightGBM chosen for fast training on tabular features. Reports MAE vs persistence baseline (tomorrow = today). If LightGBM misbehaves, fallback to seasonal-naive + wind-correction, clearly labeled.

## D7 — Synthetic Images via Matplotlib
12 programmatically generated scene images (garbage burning, dust, smoke, fog, clean sky). Good enough for Gemini classification. Real photos would be sourced for production deployment.

## D8 — Satellite: Static Overlays + Earth Engine Documentation
Pre-computed AOD heatmap PNGs for demo. Google Earth Engine pipeline (Sentinel-5P NO2/aerosol via ee.ImageCollection) documented with actual code in README. NASA GIBS XYZ tiles as live fallback layer.

## D9 — WhatsApp Alert: Format-Compatible Webhook
POST /webhook/alert emits WhatsApp Business Cloud API message format. Demo via curl script. Production wiring documented (WA Business API registration, webhook verification).

## D10 — Frontend: Next.js 14 App Router
Fastest path to a polished two-view app (citizen mobile + municipal dashboard). Static export possible for Firebase Hosting.

## D11 — Deployment: Cloud Run + Firebase Hosting
Backend → Docker → Cloud Run (stateless, scales to zero). Frontend → Firebase Hosting. Full gcloud commands in DEPLOY.md. Fallback to Render/Railway documented if billing blocks.

## D12 — Frontend Overhaul: 3D Command Center
- **Map Tech (Deck.GL over R3F inset):** Chose Deck.GL (Option A) to overlay perfectly on a MapLibre base. Supports high-performance 3D visualization (Heatmaps, extruded Hotspot Columns) mapped cleanly to geo-coordinates. Much more robust for a "mission control" map than R3F.
- **Landing Page (R3F):** Built a stylized 3D city scene. Adopted the fallback approach (auto-orbit background + HTML scroll sections) to guarantee rock-solid scroll behavior for the deadline while maintaining the cinematic particle plumes.
- **Citizen View (/report):** Maintained strict boundaries—absolutely zero Three.js code is loaded here. Target payload is <150KB.
- **Bundle Target:** The /command route was completely refactored. `npm run build` confirmed that the Next.js chunks are properly split, keeping the command center robust and the citizen view ultra-light.

### 🌟 Demo Script Addendum
1. **Landing (The Hook):** Open `/`. Show the dusk city view with the "City Average: 92" card. 
2. **The Pivot:** Scroll down to Beat 2. "But city averages miss the reality." Show Hotspot A at "380 SEVERE". The 3D scene continues to orbit, showing the red particle plumes rising from the geometry.
3. **Multi-Signal Fusion:** Scroll to Beat 3. Explain how citizen reports + sensors + satellite AOD lock together. Click "Open Command Center".
4. **Command Center Map:** In `/command`, toggle the layers on the left side of the map (Sensors, Reports, Hotspots, Satellite). Point out the 3D extruded columns representing hotspots. Show the Forecast time-slider scrubbing the heatmap.
5. **Hotspot Deep-Dive:** In the Right Panel, click the top "Dispatch Queue" item (Hotspot B). This opens `/command/hotspot/[id]`.
6. **The Dossier:** Scroll down the dossier. Point out the "ZERO CITIZEN REPORTS" badge, showing how the system found invisible pollution via the Sensor Grid + Satellite AOD fusion. Show the recommended WhatsApp dispatch payload.
7. **Citizen Report Flow:** Finally, navigate to `/report`. Show the light, mobile-first flow. Click the camera, then location, and show the final Gemini classification card with its subtle 3D tilt.
