# Environment Variables

This document describes all environment variables used by VayuDrishti.

## Backend (`/backend`)

| Variable | Required | Description |
|----------|----------|-------------|
| `GEMINI_API_KEY` | Yes | Google Gemini API key for Vision and NLP |
| `GCP_PROJECT_ID` | No | Google Cloud Project ID (for Cloud Run deployment) |
| `GCP_REGION` | No | GCP Region (default: `asia-south1`) |

## Frontend (`/frontend`)

| Variable | Required | Description |
|----------|----------|-------------|
| `NEXT_PUBLIC_API_URL` | Yes | Backend API URL (default: `http://localhost:8000`) |

## Setup

1. Copy `.env.example` to `.env` in the project root
2. Fill in your `GEMINI_API_KEY`
3. For production, set `NEXT_PUBLIC_API_URL` in `frontend/.env.production`
