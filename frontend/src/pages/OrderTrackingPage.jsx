import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";

import { getPublicOrderTracking } from "../services/api";

const statusSteps = [
  ["assigned", "Order assigned"],
  ["picked_up", "Picked up"],
  ["delivered", "Delivered"],
];

function formatStatus(status) {
  return status.replace("_", " ");
}

function formatTimestamp(value) {
  if (!value) {
    return "";
  }
  return new Date(value).toLocaleString();
}

export default function OrderTrackingPage() {
  const { trackingToken } = useParams();
  const [order, setOrder] = useState(null);
  const [error, setError] = useState("");
  const [lastChecked, setLastChecked] = useState(null);

  useEffect(() => {
    let active = true;
    let requestInFlight = false;

    async function refreshOrder() {
      if (requestInFlight) {
        return;
      }

      requestInFlight = true;
      try {
        const response = await getPublicOrderTracking(trackingToken);
        if (active) {
          setOrder(response.data);
          setError("");
          setLastChecked(new Date());
        }
      } catch (requestError) {
        if (active) {
          setError(
            requestError.response?.status === 404
              ? "This tracking link is invalid."
              : "Tracking information is temporarily unavailable. Please try again.",
          );
        }
      } finally {
        requestInFlight = false;
      }
    }

    refreshOrder();
    const intervalId = window.setInterval(refreshOrder, 15000);

    return () => {
      active = false;
      window.clearInterval(intervalId);
    };
  }, [trackingToken]);

  const currentStep = order
    ? statusSteps.findIndex(([status]) => status === order.status)
    : -1;
  const hasLocation =
    order?.latitude !== null &&
    order?.latitude !== undefined &&
    order?.longitude !== null &&
    order?.longitude !== undefined;
  const mapUrl = hasLocation
    ? `https://www.openstreetmap.org/?mlat=${order.latitude}&mlon=${order.longitude}#map=16/${order.latitude}/${order.longitude}`
    : null;

  return (
    <main className="min-h-screen px-4 py-10 sm:px-6">
      <div className="mx-auto max-w-xl">
        <p className="text-sm font-semibold uppercase tracking-wide text-blue-600">
          Phase 7
        </p>
        <h1 className="mt-1 text-3xl font-bold text-slate-900">
          Delivery tracking
        </h1>
        <p className="mt-2 text-sm text-slate-600">
          This page refreshes automatically while your delivery is in progress.
        </p>

        {error ? (
          <p role="alert" className="mt-6 rounded-lg bg-red-50 p-4 text-sm text-red-700">
            {error}
          </p>
        ) : null}

        {!order ? (
          !error ? (
            <p className="mt-8 text-sm text-slate-600">
              Loading tracking information...
            </p>
          ) : null
        ) : (
          <section className="mt-8 rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
            <p className="text-sm text-slate-500">Order</p>
            <h2 className="mt-1 text-xl font-semibold text-slate-900">
              {order.order_number}
            </h2>
            <p className="mt-4 text-sm text-slate-600">
              Current status:{" "}
              <span className="font-semibold capitalize text-slate-900">
                {formatStatus(order.status)}
              </span>
            </p>

            <ol className="mt-6 space-y-3">
              {statusSteps.map(([status, label], index) => {
                const isComplete = currentStep >= index;
                return (
                  <li
                    key={status}
                    className={`flex items-center gap-3 text-sm ${
                      isComplete ? "font-medium text-blue-700" : "text-slate-400"
                    }`}
                  >
                    <span
                      aria-hidden="true"
                      className={`h-2.5 w-2.5 rounded-full ${
                        isComplete ? "bg-blue-600" : "bg-slate-300"
                      }`}
                    />
                    {label}
                  </li>
                );
              })}
            </ol>

            <div className="mt-6 border-t border-slate-200 pt-5">
              <h3 className="font-semibold text-slate-900">Delivery location</h3>
              {hasLocation ? (
                <>
                  <p className="mt-2 text-sm text-slate-600">
                    Last updated: {formatTimestamp(order.location_updated_at)}
                  </p>
                  <a
                    href={mapUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-3 inline-flex rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
                  >
                    View latest location on map
                  </a>
                </>
              ) : (
                <p className="mt-2 text-sm text-slate-600">
                  {order.status === "picked_up"
                    ? "The delivery partner has not shared a location yet."
                    : "A live location will be available after pickup while sharing is active."}
                </p>
              )}
            </div>

            {lastChecked ? (
              <p className="mt-5 text-xs text-slate-500">
                Last checked {formatTimestamp(lastChecked.toISOString())}
              </p>
            ) : null}
          </section>
        )}
      </div>
    </main>
  );
}
