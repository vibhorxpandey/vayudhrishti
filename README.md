# 🌪️ VayuDrishti (Eye on the Wind)

<p align="center">
  <em>A hyperlocal, multi-modal pollution intelligence platform for city administrators.</em>
</p>

---

## 🔗 Live Links
- **Command Center Dashboard:** [https://vayudhrishti.vercel.app](https://vayudhrishti.vercel.app)
- **Citizen Report Portal:** [https://vayudhrishti.vercel.app/report](https://vayudhrishti.vercel.app/report)

---

## 🚨 The Problem: Why is this necessary?

Currently, city administrators and pollution control boards suffer from **"Pollution Blindness"**. 
While cities may have 5-10 highly accurate Continuous Ambient Air Quality Monitoring Stations (CAAQMS), these stations only provide a macro-level average. A city average of 92 AQI completely masks the reality of a localized garbage fire or a severe construction dust cloud generating 400+ AQI in a specific ward. 

Without granular, real-time data, administrators are forced into reactive, city-wide bans instead of proactive, surgical interventions. 

## 💡 The Solution & Benefits

**VayuDrishti** fuses three disparate data signals into one cohesive "Mission Control" dashboard:
1. **Dense Low-Cost Sensor Networks:** Tracks micro-variations across every city block.
2. **Citizen Reports (Gemini Vision AI):** Crowdsources on-the-ground visual evidence (e.g., illegal garbage burning), automatically classified and scored for severity by AI.
3. **Predictive AI (LightGBM):** Learns from historical time-lags, wind vectors, and local recurrence data to forecast PM2.5 spikes up to 24 hours in advance.

### Benefits to Administrators
- **Surgical Dispatch:** Deploy enforcement teams precisely where illegal burning or dust is occurring *right now*.
- **Preemptive Action:** 24-hour predictive modeling allows cities to deploy water sprinklers to specific wards *before* a predicted spike occurs.
- **Inclusive Engagement:** Citizens can report issues in their native language (Hindi/English) via text or voice, without needing technical expertise.

---

## 🏗️ Architecture

```mermaid
graph TD
    subaxis1(Citizen Endpoints)
    Citizen[Citizen Web App] -->|Photo/Voice/Text| Backend
    
    subaxis2(Data Ingestion)
    Sensors[Low-Cost IoT Grid] -->|PM2.5 / Weather| Backend
    Satellite[Satellite AOD Data] -->|GeoTIFF| Backend

    subaxis3(VayuDrishti Core Backend - FastAPI)
    Backend --> Vision[Gemini Multimodal Vision AI\n- Classifies imagery\n- Assigns severity]
    Backend --> ML[LightGBM Forecaster\n- Wind Vector Analysis\n- 24h Spike Prediction]
    Backend --> Fusion[Fusion Engine\n- Validates sensor drift\n- Correlates reports]
    
    Vision --> DataState[(In-Memory App State)]
    ML --> DataState
    Fusion --> DataState

    subaxis4(Administrator Command Center)
    DataState <-->|REST API| NextJS[Next.js + Deck.GL Frontend]
    NextJS --> Map[3D Multi-Layer Map\nHotspots, Reports, Forecasts]
    NextJS --> NLP[Gemini NLP Interface\n'Ask the City']
```

---

## 🚀 How to Use the Platform

### 1. The Citizen Experience (Reporting)
1. Navigate to the **[Citizen Report Portal](https://vayudhrishti.vercel.app/report)**.
2. Select your preferred language (English/Hindi).
3. **Take a Photo** of the pollution source (or use the Voice Intake for low-literacy accessibility).
4. **Confirm Location**. The Gemini Multimodal AI will instantly classify the event (e.g., "Garbage Burning") and assign a severity score out of 5.

### 2. The Administrator Experience (Command Center)
1. Navigate to the **[Command Center Dashboard](https://vayudhrishti.vercel.app)**.
2. **Layer Toggling:** Use the floating controls on the left to toggle between raw Sensor data, Citizen Reports, AI-detected Hotspots, and Satellite AOD imagery.
3. **Map Tooltips:** Hover over any 3D column on the map to see real-time PM2.5 readings and AI severity scores.
4. **Time-Scrubbing Forecast:** Use the slider at the bottom of the screen to look up to 24 hours into the future. The map will dynamically update to show predicted hotspots based on the LightGBM model.
5. **Ask the City:** Open the "ASK THE CITY" tab on the right panel. Type natural language queries like *"Which ward has the most garbage burning reports today?"* and the Gemini NLP engine will instantly analyze the data grid and provide an answer.

---

## 💻 Tech Stack

*   **Frontend:** Next.js 14, React Three Fiber, Deck.GL, Framer Motion
*   **Backend:** Python 3, FastAPI, LightGBM, Pandas
*   **AI/ML:** Google Gemini API (Vision & Text)
*   **Infrastructure:** Vercel (Frontend), Ngrok/Localtunnel (Backend Demo Tunnel)

---

## ⚙️ Running Locally

1. **Clone the repository:**
   ```bash
   git clone https://github.com/vibhorxpandey/vayudhrishti.git
   ```

2. **Start the Backend:**
   ```bash
   cd backend
   pip install -r requirements.txt
   export GEMINI_API_KEY="your_api_key_here"
   python -m uvicorn main:app --port 8000 --reload
   ```

3. **Start the Frontend:**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
