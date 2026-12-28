# Phase 1 Backend

## Setup

1. Create a virtual environment.
2. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env`.
4. Configure PostgreSQL values in `.env`.
5. Generate migrations:

   ```powershell
   python manage.py makemigrations users delivery_partners
   ```

6. Apply migrations:

   ```powershell
   python manage.py migrate
   ```

7. Create an administrator:

   ```powershell
   python manage.py createsuperuser
   ```

8. Start the backend:

   ```powershell
   python manage.py runserver
   ```

## Local SQLite Testing

Set `DB_ENGINE=sqlite` in `.env`, then run:

```powershell
python manage.py test apps.delivery_partners
```

## API Endpoints

- `POST /api/delivery-partners/register/`
- `GET /api/delivery-partners/check-availability/?email=...`
- `GET /api/delivery-partners/check-availability/?mobile_number=...`
- `POST /api/delivery-partners/login/`
- `GET /api/delivery-partners/profile/` (JWT required)
- `GET /admin/`

The login endpoint accepts `identifier` (email or mobile number) and `password`,
and returns access and refresh JWTs.

