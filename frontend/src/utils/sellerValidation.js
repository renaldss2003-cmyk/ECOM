const MOBILE_PATTERN = /^[0-9]{10,15}$/;
const GST_PATTERN = /^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$/;
const LOGO_EXTENSIONS = /\.(jpg|jpeg|png)$/i;
const MAX_LOGO_SIZE = 5 * 1024 * 1024;
const BUSINESS_TYPES = new Set([
  "individual",
  "proprietorship",
  "partnership",
  "llp",
  "private_limited",
  "other",
]);

export function validateSellerRegistrationForm(form) {
  const errors = {};

  if (form.full_name.trim().length < 2) {
    errors.full_name = "Full name must contain at least 2 characters.";
  }
  if (!form.email.trim()) {
    errors.email = "Email is required.";
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) {
    errors.email = "Enter a valid email address.";
  }
  if (!MOBILE_PATTERN.test(form.mobile_number.trim())) {
    errors.mobile_number = "Mobile number must contain 10 to 15 digits.";
  }
  if (form.password.length < 8) {
    errors.password = "Password must contain at least 8 characters.";
  }
  if (form.password !== form.confirm_password) {
    errors.confirm_password = "Passwords do not match.";
  }
  if (!form.business_name.trim()) {
    errors.business_name = "Business/store name is required.";
  }
  if (!BUSINESS_TYPES.has(form.business_type)) {
    errors.business_type = "Select a valid business type.";
  }
  ["address", "city", "state", "postal_code"].forEach((field) => {
    if (!form[field].trim()) {
      errors[field] = `${field[0].toUpperCase()}${field.slice(1)} is required.`;
    }
  });
  if (
    form.gst_number.trim() &&
    !GST_PATTERN.test(form.gst_number.trim().toUpperCase())
  ) {
    errors.gst_number = "Enter a valid 15-character GST number.";
  }
  if (form.business_logo) {
    if (!LOGO_EXTENSIONS.test(form.business_logo.name)) {
      errors.business_logo = "Business logo must be a JPG, JPEG, or PNG image.";
    } else if (form.business_logo.size > MAX_LOGO_SIZE) {
      errors.business_logo = "Business logo must be no larger than 5 MB.";
    }
  }

  return errors;
}
