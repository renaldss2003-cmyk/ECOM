# Phase 1 Frontend

## Setup

1. Copy `.env.example` to `.env`.
2. Install dependencies:

   ```powershell
   npm install
   ```

3. Start the frontend:

   ```powershell
   npm run dev
   ```

4. Open `http://localhost:5173/register` to register or
   `http://localhost:5173/login` to sign in.

The dashboard at `http://localhost:5173/dashboard` requires a valid JWT
stored by the login page.

## Tests

```powershell
npm test
```

## Build

```powershell
npm run build
```

