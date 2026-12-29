import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import { ErrorAlert, SuccessAlert } from "../components/Alert";
import FileField from "../components/FileField";
import FormField from "../components/FormField";
import {
  clearDeliveryPartnerAuth,
  getDeliveryPartnerOrders,
  getDeliveryPartnerProfile,
  updateDeliveryPartnerOrderLocation,
  updateDeliveryPartnerOrderStatus,
  updateDeliveryPartnerProfile,
} from "../services/api";

const editableFields = [
  ["full_name", "Full name", "text"],
  ["email", "Email", "email"],
  ["mobile_number", "Mobile number", "tel"],
  ["address", "Address", "text"],
  ["city", "City", "text"],
  ["state", "State", "text"],
  ["vehicle_registration_number", "Vehicle registration number", "text"],
  ["driving_license_number", "Driving licence number", "text"],
];

const fileFields = [
  [
    "profile_photo",
    "Profile photo",
    "image/jpeg,image/png",
    "has_profile_photo",
  ],
  [
    "driving_license_document",
    "Driving licence document",
    "image/jpeg,image/png,application/pdf",
    "has_driving_license_document",
  ],
  [
    "vehicle_rc_document",
    "Vehicle RC document",
    "image/jpeg,image/png,application/pdf",
    "has_vehicle_rc_document",
  ],
  [
    "identity_proof_document",
    "Identity proof document",
    "image/jpeg,image/png,application/pdf",
    "has_identity_proof_document",
  ],
];

function getErrorMessage(error, fallback = "Could not save your profile. Please try again.") {
  const data = error.response?.data;
  if (!data) {
    return fallback;
  }
  return Object.values(data)
    .flat()
    .join(" ");
}

function toDraft(profile) {
  return Object.fromEntries(
    editableFields.map(([name]) => [name, profile[name] || ""]).concat([
      ["vehicle_type", profile.vehicle_type],
    ]),
  );
}

export default function DeliveryPartnerDashboardPage() {
  const navigate = useNavigate();
  const [profile, setProfile] = useState(null);
  const [orders, setOrders] = useState([]);
  const [orderError, setOrderError] = useState("");
  const [draft, setDraft] = useState({});
  const [files, setFiles] = useState({});
  const [formError, setFormError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  const [isSaving, setIsSaving] = useState(false);
  const [isTogglingAvailability, setIsTogglingAvailability] = useState(false);
  const [updatingOrderId, setUpdatingOrderId] = useState(null);
  const [trackingOrderId, setTrackingOrderId] = useState(null);
  const [locationError, setLocationError] = useState("");
  const locationWatchId = useRef(null);
  const lastLocationSentAt = useRef(0);
  const locationRequestInFlight = useRef(false);

  function stopLocationTracking() {
    if (locationWatchId.current !== null) {
      navigator.geolocation.clearWatch(locationWatchId.current);
      locationWatchId.current = null;
    }
    setTrackingOrderId(null);
  }

  useEffect(
    () => () => {
      if (
        locationWatchId.current !== null &&
        navigator.geolocation
      ) {
        navigator.geolocation.clearWatch(locationWatchId.current);
      }
    },
    [],
  );

  useEffect(() => {
    let active = true;
    getDeliveryPartnerProfile()
      .then((response) => {
        if (active) {
          setProfile(response.data);
          setDraft(toDraft(response.data));
          getDeliveryPartnerOrders()
            .then((ordersResponse) => {
              if (active) {
                setOrders(ordersResponse.data);
              }
            })
            .catch((error) => {
              if (active) {
                setOrderError(
                  getErrorMessage(
                    error,
                    "Could not load assigned orders. Please refresh the page.",
                  ),
                );
              }
            });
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

  function handleDraftChange(event) {
    const { name, value } = event.target;
    setDraft((current) => ({ ...current, [name]: value }));
    setFormError("");
    setSuccessMessage("");
  }

  function handleFileChange(name, file) {
    setFiles((current) => ({ ...current, [name]: file }));
    setFormError("");
    setSuccessMessage("");
  }

  async function handleSave(event) {
    event.preventDefault();
    setIsSaving(true);
    setFormError("");
    setSuccessMessage("");

    const formData = new FormData();
    Object.entries(draft).forEach(([name, value]) => {
      formData.append(name, value);
    });
    Object.entries(files).forEach(([name, file]) => {
      if (file) {
        formData.append(name, file);
      }
    });

    try {
      const response = await updateDeliveryPartnerProfile(formData);
      const updatedProfile = response.data;
      setProfile(updatedProfile);
      setDraft(toDraft(updatedProfile));
      setFiles({});
      setSuccessMessage(
        updatedProfile.verification_status === "pending"
          ? "Profile saved. Your changes require administrator re-verification."
          : "Profile saved.",
      );
    } catch (error) {
      setFormError(getErrorMessage(error));
    } finally {
      setIsSaving(false);
    }
  }

  async function handleAvailabilityToggle() {
    setIsTogglingAvailability(true);
    setFormError("");
    setSuccessMessage("");
    const formData = new FormData();
    formData.append("is_available", String(!profile.is_available));

    try {
      const response = await updateDeliveryPartnerProfile(formData);
      setProfile(response.data);
      setSuccessMessage(
        response.data.is_available
          ? "You are now available for deliveries."
          : "You are now unavailable for deliveries.",
      );
    } catch (error) {
      setFormError(getErrorMessage(error));
    } finally {
      setIsTogglingAvailability(false);
    }
  }

  async function handleOrderStatusChange(order, nextStatus) {
    setUpdatingOrderId(order.id);
    setOrderError("");

    try {
      const response = await updateDeliveryPartnerOrderStatus(
        order.id,
        nextStatus,
      );
      setOrders((current) =>
        current.map((item) => (item.id === order.id ? response.data : item)),
      );
      if (nextStatus === "delivered" && trackingOrderId === order.id) {
        stopLocationTracking();
      }
    } catch (error) {
      setOrderError(
        getErrorMessage(
          error,
          "Could not update the order status. Please try again.",
        ),
      );
    } finally {
      setUpdatingOrderId(null);
    }
  }

  function startLocationTracking(orderId) {
    if (!navigator.geolocation) {
      setLocationError("Location sharing is not supported by this browser.");
      return;
    }
    if (locationWatchId.current !== null) {
      navigator.geolocation.clearWatch(locationWatchId.current);
    }
    setLocationError("");
    lastLocationSentAt.current = 0;
    locationRequestInFlight.current = false;
    setTrackingOrderId(orderId);
    locationWatchId.current = navigator.geolocation.watchPosition(
      async ({ coords }) => {
        const now = Date.now();
        if (
          now - lastLocationSentAt.current < 10000 ||
          locationRequestInFlight.current
        ) {
          return;
        }

        lastLocationSentAt.current = now;
        locationRequestInFlight.current = true;
        try {
          const response = await updateDeliveryPartnerOrderLocation(
            orderId,
            Number(coords.latitude.toFixed(6)),
            Number(coords.longitude.toFixed(6)),
          );
          setLocationError("");
          setOrders((current) =>
            current.map((item) =>
              item.id === orderId ? response.data : item,
            ),
          );
        } catch (error) {
          setLocationError(
            getErrorMessage(
              error,
              "Could not update your location. Please try again.",
            ),
          );
        } finally {
          locationRequestInFlight.current = false;
        }
      },
      (error) => {
        setLocationError(`Location sharing failed: ${error.message}`);
        stopLocationTracking();
      },
      { enableHighAccuracy: true, maximumAge: 10000, timeout: 15000 },
    );
  }

  return (
    <main className="min-h-screen px-4 py-8 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-3xl">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-sm font-semibold uppercase tracking-wide text-blue-600">
              Phase 6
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
          <>
            <section className="mt-8 rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                  <h2 className="text-xl font-semibold text-slate-900">
                    Availability
                  </h2>
                  <p className="mt-1 text-sm text-slate-600">
                    Verification status:{" "}
                    <span className="font-medium capitalize">
                      {profile.verification_status}
                    </span>
                  </p>
                </div>
                <button
                  type="button"
                  onClick={handleAvailabilityToggle}
                  disabled={
                    profile.verification_status !== "approved" ||
                    isTogglingAvailability
                  }
                  className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300"
                >
                  {isTogglingAvailability
                    ? "Updating..."
                    : profile.is_available
                      ? "Go offline"
                      : "Go online"}
                </button>
              </div>
              {profile.verification_status !== "approved" ? (
                <p className="mt-3 text-sm text-slate-500">
                  Availability can be enabled after your profile is approved.
                </p>
              ) : null}
            </section>

            <section className="mt-6 rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
              <h2 className="text-xl font-semibold text-slate-900">
                Assigned orders
              </h2>
              <p className="mt-1 text-sm text-slate-600">
                Update each delivery as you pick it up and complete it.
              </p>
              {orderError ? (
                <p role="alert" className="mt-4 text-sm text-red-700">
                  {orderError}
                </p>
              ) : null}
              {locationError ? (
                <p role="alert" className="mt-2 text-sm text-red-700">
                  {locationError}
                </p>
              ) : null}
              {orders.length === 0 && !orderError ? (
                <p className="mt-4 text-sm text-slate-500">
                  No orders are currently assigned to you.
                </p>
              ) : null}
              <div className="mt-4 space-y-4">
                {orders.map((order) => (
                  <article
                    key={order.id}
                    className="rounded-xl border border-slate-200 p-4"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <h3 className="font-semibold text-slate-900">
                          Order {order.order_number}
                        </h3>
                        <p className="mt-1 text-sm text-slate-600">
                          {order.recipient_name} · {order.recipient_phone}
                        </p>
                        <p className="mt-1 text-sm text-slate-600">
                          {order.delivery_address}
                        </p>
                        <p className="mt-2 text-sm font-medium capitalize text-slate-700">
                          Status: {order.status.replace("_", " ")}
                        </p>
                        {order.latitude !== null &&
                        order.latitude !== undefined ? (
                          <p className="mt-1 text-xs text-slate-500">
                            Last shared location: {order.latitude},{" "}
                            {order.longitude}
                          </p>
                        ) : null}
                      </div>
                      <div className="flex flex-col items-start gap-2">
                        {order.status === "picked_up" ? (
                          <button
                            type="button"
                            onClick={() =>
                              trackingOrderId === order.id
                                ? stopLocationTracking()
                                : startLocationTracking(order.id)
                            }
                            disabled={
                              trackingOrderId !== null &&
                              trackingOrderId !== order.id
                            }
                            className="rounded-lg border border-blue-600 px-4 py-2 text-sm font-semibold text-blue-700 hover:bg-blue-50 disabled:cursor-not-allowed disabled:opacity-60"
                          >
                            {trackingOrderId === order.id
                              ? "Stop sharing location"
                              : "Share live location"}
                          </button>
                        ) : null}
                        {order.status !== "delivered" ? (
                          <button
                            type="button"
                            onClick={() =>
                              handleOrderStatusChange(
                                order,
                                order.status === "assigned"
                                  ? "picked_up"
                                  : "delivered",
                              )
                            }
                            disabled={updatingOrderId !== null}
                            className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
                          >
                            {updatingOrderId === order.id
                              ? "Updating..."
                              : order.status === "assigned"
                                ? "Mark picked up"
                                : "Mark delivered"}
                          </button>
                        ) : null}
                      </div>
                    </div>
                  </article>
                ))}
              </div>
            </section>

            <form
              onSubmit={handleSave}
              className="mt-6 space-y-6 rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200"
            >
              <div>
                <h2 className="text-xl font-semibold text-slate-900">
                  Edit profile
                </h2>
                <p className="mt-1 text-sm text-slate-600">
                  Changes to your personal or vehicle details require
                  administrator re-verification.
                </p>
              </div>

              <ErrorAlert message={formError} />
              <SuccessAlert message={successMessage} />

              <div className="grid gap-4 sm:grid-cols-2">
                {editableFields.map(([name, label, type]) => (
                  <FormField
                    key={name}
                    name={name}
                    label={label}
                    type={type}
                    value={draft[name] || ""}
                    onChange={handleDraftChange}
                    required
                  />
                ))}
                <div>
                  <label
                    htmlFor="field-vehicle_type"
                    className="mb-1 block text-sm font-medium text-slate-700"
                  >
                    Vehicle type
                  </label>
                  <select
                    id="field-vehicle_type"
                    name="vehicle_type"
                    value={draft.vehicle_type || ""}
                    onChange={handleDraftChange}
                    required
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  >
                    {[
                      ["bike", "Bike"],
                      ["scooter", "Scooter"],
                      ["bicycle", "Bicycle"],
                      ["auto", "Auto"],
                      ["other", "Other"],
                    ].map(([value, label]) => (
                      <option key={value} value={value}>
                        {label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                {fileFields.map(([name, label, accept, hasFileKey]) => (
                  <div key={name}>
                    <FileField
                      name={name}
                      label={label}
                      accept={accept}
                      onChange={handleFileChange}
                    />
                    {profile[hasFileKey] ? (
                      <p className="mt-1 text-xs text-slate-500">
                        A file is saved. Upload a replacement if needed.
                      </p>
                    ) : null}
                  </div>
                ))}
              </div>

              <button
                type="submit"
                disabled={isSaving}
                className="rounded-lg bg-slate-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-slate-700 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {isSaving ? "Saving..." : "Save profile"}
              </button>
            </form>
          </>
        )}
      </div>
    </main>
  );
}
