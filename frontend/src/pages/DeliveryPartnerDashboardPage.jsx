import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import {
  clearDeliveryPartnerAuth,
  getDeliveryPartnerProfile,
} from "../services/api";

export default function DeliveryPartnerDashboardPage() {
  const navigate = useNavigate();
  const [profile, setProfile] = useState(null);

  useEffect(() => {
    let active = true;
    getDeliveryPartnerProfile()
      .then((response) => {
        if (active) {
          setProfile(response.data);
        }
      })
      .catch(() => {
        if (active) {
          clearDeliveryPartnerAuth();
          navigate("/login", { replace: true });
        }
      });
    return () => {
      active = false;
    };
  }, [navigate]);

  function handleLogout() {
    clearDeliveryPartnerAuth();
    navigate("/login", { replace: true });
  }

  return (
    <main className="min-h-screen px-4 py-8 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-3xl">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-sm font-semibold uppercase tracking-wide text-blue-600">
              Phase 2
            </p>
            <h1 className="mt-1 text-3xl font-bold text-slate-900">
              Delivery Partner Dashboard
            </h1>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
          >
            Logout
          </button>
        </div>

        {!profile ? (
          <p className="mt-8 text-sm text-slate-600">Loading profile...</p>
        ) : (
          <section className="mt-8 rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
            <h2 className="text-xl font-semibold text-slate-900">
              Welcome, {profile.full_name}
            </h2>
            <dl className="mt-6 grid gap-4 sm:grid-cols-2">
              <div>
                <dt className="text-sm text-slate-500">Email</dt>
                <dd className="mt-1 font-medium text-slate-900">
                  {profile.email}
                </dd>
              </div>
              <div>
                <dt className="text-sm text-slate-500">Mobile number</dt>
                <dd className="mt-1 font-medium text-slate-900">
                  {profile.mobile_number}
                </dd>
              </div>
              <div>
                <dt className="text-sm text-slate-500">Verification status</dt>
                <dd className="mt-1 font-medium capitalize text-slate-900">
                  {profile.verification_status}
                </dd>
              </div>
            </dl>
          </section>
        )}
      </div>
    </main>
  );
}
