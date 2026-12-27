# E-Commerce Delivery Partner Management System

## Phase 1 — Delivery Partner Registration

This repository currently implements Phase 1 only.

### Structure

- `backend/` — Django REST Framework API and Django admin.
- `frontend/` — React and Tailwind registration interface.

### Start the Backend

```powershell
cd backend
python -m pip install -r requirements.txt
copy .env.example .env
python manage.py makemigrations users delivery_partners
python manage.py migrate
python manage.py runserver
```

### Start the Frontend

```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

Open `http://localhost:5173/register`.

