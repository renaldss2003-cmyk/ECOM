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
- `PATCH /api/delivery-partners/profile/` (JWT required)
- `GET /api/delivery-partners/orders/` (JWT required)
- `PATCH /api/delivery-partners/orders/<id>/status/` (JWT required)
- `PATCH /api/delivery-partners/orders/<id>/location/` (JWT required)
- `GET /api/delivery-partners/track/<tracking_token>/` (public tracking link)
- `GET /admin/`

The login endpoint accepts `identifier` (email or mobile number) and `password`,
and returns access and refresh JWTs.

## Phase 3 Verification Workflow

In Django admin, open **Delivery partner profiles** to review documents and
select one or more pending applications. Use the **Approve selected delivery
partners** or **Reject selected delivery partners** actions.

Rejections require admin notes when editing a profile. Bulk rejection adds a
default note that an administrator can replace with a specific reason.

## Phase 4 Profile Management

Delivery partners can update their personal, contact, address, vehicle, and
document details through `PATCH /api/delivery-partners/profile/`. Changes to
reviewed profile data reset verification to pending and disable availability.
Availability is controlled with the same endpoint using `{"is_available": true}`
or `{"is_available": false}`; only approved partners can go online.

## Phase 5 Order Assignment and Delivery Status

Create orders in Django admin and assign them to an approved, available
delivery partner. Partners can view their assigned orders in the dashboard.
The status endpoint accepts `{"status": "picked_up"}` for assigned orders and
`{"status": "delivered"}` for picked-up orders; other transitions are rejected.

## Phase 6 Delivery Location Sharing

For a picked-up order, the assigned partner can send their current position:

```json
{"latitude": 13.0827, "longitude": 80.2707}
```

Coordinates must be within valid latitude/longitude ranges. The latest fix is
included in the partner's assigned-order response and shown on the order in
Django admin. Sharing is opt-in from the dashboard, browser geolocation must be
allowed, and the browser requires HTTPS (or localhost). Marking an order
delivered clears its saved location. Phase 6 does not include customer-facing
tracking.

## Phase 7 Customer-Facing Order Tracking

Every order has a unique, unguessable tracking token. Administrators can find
the token on the order in Django admin and share a frontend URL of the form
`/track/<tracking_token>` with the recipient. The frontend polls the public
tracking endpoint every 15 seconds and shows order number, status, and the
latest location when the delivery partner is sharing it.

The public response intentionally omits the recipient's name, phone number,
delivery address, and delivery partner details. Treat the URL as a bearer link:
anyone who has it can access the limited tracking information. The endpoint is
rate-limited separately to support periodic page refreshes. Automated link
delivery and customer notifications are added in Phase 8.

## Phase 8 Customer Email Notifications

Creating an order in Django admin sends the recipient an assignment email with
the tracking link. The assigned delivery partner's pickup and delivery status
changes send subsequent email updates with the same link. A recipient email is
required when creating an order; email addresses are not included in API
responses.

By default, email messages are printed to the backend console. To send real
email, set `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend` and
configure `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`,
`EMAIL_USE_TLS`, and `DEFAULT_FROM_EMAIL` in `.env`. `FRONTEND_BASE_URL`
controls the origin used in tracking links. Orders created before Phase 8 need
a recipient email added in Django admin before customer notifications can be
sent for them.

