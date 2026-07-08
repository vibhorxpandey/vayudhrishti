# 🌪️ VayuDrishti 

**VayuDrishti** (Eye on the Wind) is a hyperlocal, multi-modal pollution intelligence platform designed for city administrators. It fuses real-time low-cost sensor data, satellite AOD (Aerosol Optical Depth), and citizen-reported imagery into a single "Mission Control" dashboard to accurately predict and pinpoint pollution hotspots down to the ward level.

### 🔗 Live Links
- **Command Center Dashboard:** [https://vayudhrishti.vercel.app](https://vayudhrishti.vercel.app)
- **Citizen Report Portal:** [https://vayudhrishti.vercel.app/report](https://vayudhrishti.vercel.app/report)

---

## 🚀 Key Features

*   **Multi-Signal Data Fusion:** Overlays MapLibre GL JS + Deck.GL to visualize air quality sensor grids and citizen reports in a 3D environment.
*   **Predictive Hotspot Engine (LightGBM):** Uses historical time-lags, wind vectors, and local recurrence data to forecast PM2.5 spikes up to 24 hours in advance.
*   **Gemini Vision Integration:** Citizens can upload photos of pollution sources (e.g., garbage burning, construction dust). Gemini Multimodal AI classifies the imagery and assigns a severity score.
*   **"Ask the City" NLP:** Built-in chat interface powered by Gemini allows administrators to query the real-time sensor network using natural language.
*   **Inclusive & Accessible:** The citizen reporting app features Hindi language support and simulated voice intake for low-literacy users.

## 🛠️ Architecture

*   **Frontend:** Next.js 14 (App Router), React Three Fiber, Deck.GL
*   **Backend:** Python 3, FastAPI, LightGBM, Pandas
*   **AI/ML:** Google Gemini API (Vision & NLP)
*   **Deployment:** Vercel (Frontend), Localtunnel (Backend Demo Tunnel)

## 💻 Running Locally

1. **Backend (FastAPI)**
   ```bash
   cd backend
   pip install -r requirements.txt
   python -m uvicorn main:app --port 8000 --reload
   ```

2. **Frontend (Next.js)**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

*(Ensure you have your `GEMINI_API_KEY` set in the backend environment).*
