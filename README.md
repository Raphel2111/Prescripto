# PrescriptoAI 🚀

**Intelligent Inventory & Cashflow Orchestration for Modern E-commerce.**

PrescriptoAI is a high-performance inventory management and financial intelligence platform designed to move beyond passive tracking to active prescription. It helps e-commerce stores optimize stock levels, prevent stockouts, and manage cashflow with surgical precision using native SQL analytics.

## ✨ Key Features

- **Inventory Intelligence**: Dynamic ABC classification and demand forecasting.
- **Cashflow Guard**: Real-time runway calculations and risk scoring.
- **Simulation Engine**: "What-if" scenario planning for supply chain stress testing.
- **Supplier Hub**: Automated negotiation drafts and lead time management.
- **Security First**: PII-sane logging, strict CORS, and centralized JWT management.

## 🏗️ Architecture

- **Backend**: FastAPI (Python) with a modular domain-driven router structure.
- **Frontend**: React (Vite) with an atomic component design and Context API for global state.
- **Database**: PostgreSQL (SQL-native aggregations for maximum performance).
- **Communication**: RESTful API with Axios client and centralized interceptors.

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+
- PostgreSQL

### Backend Setup
1. `cd backend`
2. `python -m venv venv && source venv/bin/activate`
3. `pip install -r requirements.txt`
4. `cp .env.example .env` (Configure your secrets)
5. `uvicorn app.main:app --reload`
6. `python -m backend.app.scripts.seed_production` (Initialize with 100% usable data)

### Frontend Setup
1. `cd frontend_v2`
2. `npm install`
3. `cp .env.example .env` (Configure `VITE_API_URL`)
4. `npm run dev`

## 📖 Documentation
For detailed technical info, check the docs folder:
- [Architecture Overview](./docs/architecture.md)
- [Security Model](./docs/security.md)
- [API Reference](./docs/api_spec.md)

---
**Build for Performance. Engineered for Security.**
