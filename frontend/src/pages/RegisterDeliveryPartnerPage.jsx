import { useMemo, useState } from "react";
import { Link } from "react-router-dom";

import { ErrorAlert, SuccessAlert } from "../components/Alert";
import FileField from "../components/FileField";
import FormField from "../components/FormField";
import {
  checkDeliveryPartnerAvailability,
  registerDeliveryPartner,
} from "../services/api";
import { validateRegistrationForm } from "../utils/validation";


const INITIAL_FORM = {
  full_name: "",
  email: "",
  mobile_number: "",
  password: "",
  confirm_password: "",
  address: "",
  city: "",
  state: "",
  profile_photo: null,
  vehicle_type: "bike",
  vehicle_registration_number: "",
  driving_license_number: "",
  driving_license_document: null,
  vehicle_rc_document: null,
  identity_proof_document: null,
};

function firstError(value) {
  if (Array.isArray(value)) {
    return value[0];
  }
  return typeof value === "string" ? value : "Invalid value.";
}

export default function RegisterDeliveryPartnerPage() {
  const [form, setForm] = useState(INITIAL_FORM);
  const [errors, setErrors] = useState({});
  const [availability, setAvailability] = useState({});
  const [submitError, setSubmitError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(false);
  const [fileKey, setFileKey] = useState(0);

  const isMotorized = useMemo(
    () => form.vehicle_type !== "bicycle",
    [form.vehicle_type],
  );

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
      const response = await checkDeliveryPartnerAvailability({
        [field]: value,
      });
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
    } catch (error) {
      const apiErrors = error.response?.data?.errors || error.response?.data;
      if (apiErrors?.[field]) {
        setErrors((current) => ({
          ...current,
          [field]: firstError(apiErrors[field]),
        }));
      }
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

    const validationErrors = validateRegistrationForm(form);
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) {
      return;
    }

    setLoading(true);
    try {
      const response = await registerDeliveryPartner(buildFormData());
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
            Delivery Partner Registration
          </h1>
          <p className="mt-2 text-sm text-slate-600">
            Submit your details for administrator verification. Fields marked
            with * are required.
          </p>
          <p className="mt-3 text-sm text-slate-600">
            Already registered?{" "}
            <Link className="font-semibold text-blue-600" to="/login">
              Sign in
            </Link>
          </p>
        </div>

        <form
          onSubmit={handleSubmit}
          className="space-y-6 rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200 sm:p-8"
        >
          <SuccessAlert message={success} />
          <ErrorAlert message={submitError} />

          <section>
            <h2 className="mb-4 text-lg font-semibold">Personal information</h2>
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
              <div />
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
            <h2 className="mb-4 text-lg font-semibold">Address</h2>
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <FormField
                  label="Address"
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
            </div>
          </section>

          <section>
            <h2 className="mb-4 text-lg font-semibold">Vehicle details</h2>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label
                  htmlFor="vehicle_type"
                  className="mb-1 block text-sm font-medium text-slate-700"
                >
                  Vehicle type <span className="text-red-600">*</span>
                </label>
                <select
                  id="vehicle_type"
                  name="vehicle_type"
                  value={form.vehicle_type}
                  onChange={(event) =>
                    setField("vehicle_type", event.target.value)
                  }
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-200"
                >
                  <option value="bike">Bike</option>
                  <option value="scooter">Scooter</option>
                  <option value="bicycle">Bicycle</option>
                  <option value="auto">Auto</option>
                  <option value="other">Other</option>
                </select>
              </div>
              {isMotorized ? (
                <>
                  <FormField
                    label="Vehicle registration number"
                    name="vehicle_registration_number"
                    value={form.vehicle_registration_number}
                    onChange={(event) =>
                      setField(
                        "vehicle_registration_number",
                        event.target.value,
                      )
                    }
                    error={errors.vehicle_registration_number}
                    required
                  />
                  <FormField
                    label="Driving licence number"
                    name="driving_license_number"
                    value={form.driving_license_number}
                    onChange={(event) =>
                      setField("driving_license_number", event.target.value)
                    }
                    error={errors.driving_license_number}
                    required
                  />
                </>
              ) : null}
            </div>
          </section>

          <section>
            <h2 className="mb-4 text-lg font-semibold">Document uploads</h2>
            <div className="grid gap-4 sm:grid-cols-2">
              <FileField
                label="Profile photo"
                name="profile_photo"
                onChange={setField}
                error={errors.profile_photo}
                accept=".jpg,.jpeg,.png,image/jpeg,image/png"
                required
                fileKey={fileKey}
              />
              {isMotorized ? (
                <>
                  <FileField
                    label="Driving licence document"
                    name="driving_license_document"
                    onChange={setField}
                    error={errors.driving_license_document}
                    accept=".jpg,.jpeg,.png,.pdf,image/jpeg,image/png,application/pdf"
                    required
                    fileKey={fileKey}
                  />
                  <FileField
                    label="Vehicle RC document"
                    name="vehicle_rc_document"
                    onChange={setField}
                    error={errors.vehicle_rc_document}
                    accept=".jpg,.jpeg,.png,.pdf,image/jpeg,image/png,application/pdf"
                    required
                    fileKey={fileKey}
                  />
                </>
              ) : null}
              <FileField
                label="Identity proof document"
                name="identity_proof_document"
                onChange={setField}
                error={errors.identity_proof_document}
                accept=".jpg,.jpeg,.png,.pdf,image/jpeg,image/png,application/pdf"
                required
                fileKey={fileKey}
              />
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

