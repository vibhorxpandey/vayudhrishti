# Contributing to VayuDrishti

Thank you for your interest in contributing to VayuDrishti! This project aims to make air quality monitoring accessible and actionable for every city in India.

## How to Contribute

1. **Fork** the repository
2. **Create** a feature branch (`git checkout -b feat/amazing-feature`)
3. **Commit** your changes (`git commit -m 'feat: Add amazing feature'`)
4. **Push** to the branch (`git push origin feat/amazing-feature`)
5. **Open** a Pull Request

## Development Setup

### Backend
```bash
cd backend
pip install -r requirements.txt
export GEMINI_API_KEY="your_key"
python -m uvicorn main:app --port 8000 --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Code of Conduct

Be respectful, inclusive, and constructive. We are building civic technology for the public good.
