# MarketSphere — Multi-Vendor E-Commerce Marketplace

A scalable, production-oriented multi-vendor e-commerce marketplace built with **Django**, **Django REST Framework**, **React.js**, **Tailwind CSS**, **PostgreSQL**, **Redis**, **Celery**, and **Razorpay**.

## Quick Start (Docker)

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Start backend services:
   ```bash
   docker compose up --build
   ```
3. Run migrations:
   ```bash
   docker compose exec backend python manage.py migrate
   ```
4. Start frontend dev server:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
