import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { ErrorAlert } from "../components/Alert";
import FormField from "../components/FormField";
import {
  loginDeliveryPartner,
  saveDeliveryPartnerAuth,
} from "../services/api";

export default function LoginDeliveryPartnerPage() {
  const navigate = useNavigate();
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    if (!identifier.trim() || !password) {
      setError("Enter your email or mobile number and password.");
      return;
    }

    setLoading(true);
    try {
      const response = await loginDeliveryPartner(
        identifier.trim(),
        password,
      );
      saveDeliveryPartnerAuth(response.data);
      navigate("/dashboard");
    } catch (requestError) {
      const responseData = requestError.response?.data;
      setError(
        responseData?.detail ||
          "Login failed. Check your credentials and try again.",
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center px-4 py-8">
      <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200 sm:p-8">
        <p className="text-sm font-semibold uppercase tracking-wide text-blue-600">
          Phase 2
        </p>
        <h1 className="mt-1 text-3xl font-bold text-slate-900">
          Delivery Partner Login
        </h1>
        <p className="mt-2 text-sm text-slate-600">
          Sign in with your registered email or mobile number.
        </p>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <ErrorAlert message={error} />
          <FormField
            label="Email or mobile number"
            name="identifier"
            value={identifier}
            onChange={(event) => setIdentifier(event.target.value)}
            required
            autoComplete="username"
          />
          <FormField
            label="Password"
            name="password"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
            autoComplete="current-password"
          />
          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-blue-600 px-4 py-3 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-blue-300"
          >
            {loading ? "Signing in..." : "Sign in"}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-slate-600">
          Not registered?{" "}
          <Link className="font-semibold text-blue-600" to="/register">
            Register as a delivery partner
          </Link>
        </p>
      </div>
    </main>
  );
}
