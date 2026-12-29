import { useState } from "react";

import { ErrorAlert, SuccessAlert } from "../components/Alert";
import FileField from "../components/FileField";
import FormField from "../components/FormField";
import {
  checkSellerAvailability,
  registerSeller,
} from "../services/api";
import { validateSellerRegistrationForm } from "../utils/sellerValidation";


const INITIAL_FORM = {
  full_name: "",
  email: "",
  mobile_number: "",
  password: "",
  confirm_password: "",
  business_name: "",
  business_type: "",
  address: "",
  city: "",
  state: "",
  postal_code: "",
  gst_number: "",
  business_logo: null,
};

const BUSINESS_TYPES = [
  ["individual", "Individual"],
  ["proprietorship", "Proprietorship"],
  ["partnership", "Partnership"],
  ["llp", "Limited liability partnership"],
  ["private_limited", "Private limited"],
  ["other", "Other"],
];

function firstError(value) {
  if (Array.isArray(value)) {
    return value[0];
  }
  return typeof value === "string" ? value : "Invalid value.";
}

export default function SellerRegistrationPage() {
  const [form, setForm] = useState(INITIAL_FORM);
  const [errors, setErrors] = useState({});
  const [availability, setAvailability] = useState({});
  const [submitError, setSubmitError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(false);
  const [fileKey, setFileKey] = useState(0);

  function setField(name, value) {
    setForm((current) => ({ ...current, [name]: value }));
    setErrors((current) => ({ ...current, [name]: undefined }));
    setSubmitError("");
    setSuccess("");
    if (name === "email" || name === "mobile_number") {
      setAvailability((current) => ({ ...current, [name]: undefined }));
    }
  }

  async function checkAvailability(field) {
    const value = form[field].trim();
    if (!value) {
      return;
    }

    try {
      const response = await checkSellerAvailability({ [field]: value });
      const availabilityKey =
        field === "email" ? "email_available" : "mobile_number_available";
      const available = response.data[availabilityKey];
      setAvailability((current) => ({ ...current, [field]: available }));
      if (!available) {
        setErrors((current) => ({
          ...current,
          [field]: `This ${field === "email" ? "email" : "mobile number"} is already registered.`,
        }));
      }
    } catch {
      setSubmitError(
        "Availability could not be checked. Registration will still validate your details.",
      );
    }
  }

  function buildFormData() {
    const formData = new FormData();
    Object.entries(form).forEach(([field, value]) => {
      if (value !== null && value !== "") {
        formData.append(field, value);
      }
    });
    return formData;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setSuccess("");
    setSubmitError("");

    const validationErrors = validateSellerRegistrationForm(form);
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) {
      return;
    }

    setLoading(true);
    try {
      const response = await registerSeller(buildFormData());
      setSuccess(response.data.message);
      setForm(INITIAL_FORM);
      setAvailability({});
      setFileKey((current) => current + 1);
    } catch (error) {
      const responseData = error.response?.data;
      const apiErrors = responseData?.errors || responseData;
      if (apiErrors && typeof apiErrors === "object") {
        const fieldErrors = {};
        Object.entries(apiErrors).forEach(([field, value]) => {
          if (field !== "detail" && field !== "status_code") {
            fieldErrors[field] = firstError(value);
          }
        });
        setErrors(fieldErrors);
        setSubmitError(
          apiErrors.detail ||
            "Registration could not be completed. Check the highlighted fields.",
        );
      } else {
        setSubmitError("Unable to reach the server. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen px-4 py-8 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-4xl">
        <div className="mb-6">
          <p className="text-sm font-semibold uppercase tracking-wide text-blue-600">
            Phase 1
          </p>
          <h1 className="mt-1 text-3xl font-bold text-slate-900">
            Seller Registration
          </h1>
          <p className="mt-2 text-sm text-slate-600">
            Submit your business details for administrator verification. Fields
            marked with * are required.
          </p>
        </div>

        <form
          onSubmit={handleSubmit}
          className="space-y-6 rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200 sm:p-8"
        >
          <SuccessAlert message={success} />
          <ErrorAlert message={submitError} />

          <section>
            <h2 className="mb-4 text-lg font-semibold">Account information</h2>
            <div className="grid gap-4 sm:grid-cols-2">
              <FormField
                label="Full name"
                name="full_name"
                value={form.full_name}
                onChange={(event) => setField("full_name", event.target.value)}
                error={errors.full_name}
                required
                autoComplete="name"
              />
              <FormField
                label="Email"
                name="email"
                type="email"
                value={form.email}
                onChange={(event) => setField("email", event.target.value)}
                onBlur={() => checkAvailability("email")}
                error={errors.email}
                required
                autoComplete="email"
              />
              <p className="sm:col-span-2 -mt-3 text-xs text-slate-500">
                {availability.email === true
                  ? "Email is available."
                  : "Email availability is checked when you leave this field."}
              </p>
              <FormField
                label="Mobile number"
                name="mobile_number"
                value={form.mobile_number}
                onChange={(event) =>
                  setField("mobile_number", event.target.value)
                }
                onBlur={() => checkAvailability("mobile_number")}
                error={errors.mobile_number}
                required
                autoComplete="tel"
              />
              <p className="sm:col-span-2 -mt-3 text-xs text-slate-500">
                {availability.mobile_number === true
                  ? "Mobile number is available."
                  : "Mobile number availability is checked when you leave this field."}
              </p>
              <FormField
                label="Password"
                name="password"
                type="password"
                value={form.password}
                onChange={(event) => setField("password", event.target.value)}
                error={errors.password}
                required
                autoComplete="new-password"
              />
              <FormField
                label="Confirm password"
                name="confirm_password"
                type="password"
                value={form.confirm_password}
                onChange={(event) =>
                  setField("confirm_password", event.target.value)
                }
                error={errors.confirm_password}
                required
                autoComplete="new-password"
              />
            </div>
          </section>

          <section>
            <h2 className="mb-4 text-lg font-semibold">Business information</h2>
            <div className="grid gap-4 sm:grid-cols-2">
              <FormField
                label="Business/store name"
                name="business_name"
                value={form.business_name}
                onChange={(event) =>
                  setField("business_name", event.target.value)
                }
                error={errors.business_name}
                required
                autoComplete="organization"
              />
              <div>
                <label
                  htmlFor="business_type"
                  className="mb-1 block text-sm font-medium text-slate-700"
                >
                  Business type <span className="text-red-600">*</span>
                </label>
                <select
                  id="business_type"
                  name="business_type"
                  value={form.business_type}
                  onChange={(event) =>
                    setField("business_type", event.target.value)
                  }
                  aria-invalid={Boolean(errors.business_type)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-200"
                >
                  <option value="">Select business type</option>
                  {BUSINESS_TYPES.map(([value, label]) => (
                    <option key={value} value={value}>
                      {label}
                    </option>
                  ))}
                </select>
                {errors.business_type ? (
                  <p className="mt-1 text-xs text-red-600">
                    {errors.business_type}
                  </p>
                ) : null}
              </div>
              <div className="sm:col-span-2">
                <FormField
                  label="Business address"
                  name="address"
                  value={form.address}
                  onChange={(event) => setField("address", event.target.value)}
                  error={errors.address}
                  required
                  autoComplete="street-address"
                />
              </div>
              <FormField
                label="City"
                name="city"
                value={form.city}
                onChange={(event) => setField("city", event.target.value)}
                error={errors.city}
                required
                autoComplete="address-level2"
              />
              <FormField
                label="State"
                name="state"
                value={form.state}
                onChange={(event) => setField("state", event.target.value)}
                error={errors.state}
                required
                autoComplete="address-level1"
              />
              <FormField
                label="Postal code"
                name="postal_code"
                value={form.postal_code}
                onChange={(event) =>
                  setField("postal_code", event.target.value)
                }
                error={errors.postal_code}
                required
                autoComplete="postal-code"
              />
              <FormField
                label="GST number (optional)"
                name="gst_number"
                value={form.gst_number}
                onChange={(event) => setField("gst_number", event.target.value)}
                error={errors.gst_number}
                autoComplete="off"
              />
              <div className="sm:col-span-2">
                <FileField
                  label="Business logo (optional)"
                  name="business_logo"
                  onChange={setField}
                  error={errors.business_logo}
                  accept=".jpg,.jpeg,.png,image/jpeg,image/png"
                  fileKey={fileKey}
                />
                <p className="mt-1 text-xs text-slate-500">
                  JPG, JPEG, or PNG; maximum file size 5 MB.
                </p>
              </div>
            </div>
          </section>

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-blue-600 px-4 py-3 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-blue-300"
          >
            {loading ? "Submitting registration..." : "Submit registration"}
          </button>
        </form>
      </div>
    </main>
  );
}
