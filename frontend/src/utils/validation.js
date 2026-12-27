const MOBILE_PATTERN = /^[0-9]{10,15}$/;
const PROFILE_EXTENSIONS = /\.(jpg|jpeg|png)$/i;
const DOCUMENT_EXTENSIONS = /\.(jpg|jpeg|png|pdf)$/i;


export function validateRegistrationForm(form) {
  const errors = {};

  if (!form.full_name.trim()) {
    errors.full_name = "Full name is required.";
  }
  if (!form.email.trim()) {
    errors.email = "Email is required.";
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) {
    errors.email = "Enter a valid email address.";
  }
  if (!MOBILE_PATTERN.test(form.mobile_number)) {
    errors.mobile_number = "Mobile number must contain 10 to 15 digits.";
  }
  if (form.password.length < 8) {
    errors.password = "Password must contain at least 8 characters.";
  }
  if (form.password !== form.confirm_password) {
    errors.confirm_password = "Passwords do not match.";
  }
  ["address", "city", "state"].forEach((field) => {
    if (!form[field].trim()) {
      errors[field] = `${field[0].toUpperCase()}${field.slice(1)} is required.`;
    }
  });

  if (!form.profile_photo) {
    errors.profile_photo = "Profile photo is required.";
  } else {
    validateFile(
      form.profile_photo,
      PROFILE_EXTENSIONS,
      5 * 1024 * 1024,
      "Profile photo",
      errors,
      "profile_photo",
    );
  }

  if (!form.vehicle_type) {
    errors.vehicle_type = "Vehicle type is required.";
  }

  if (form.vehicle_type !== "bicycle") {
    if (!form.vehicle_registration_number.trim()) {
      errors.vehicle_registration_number =
        "Vehicle registration number is required.";
    }
    if (!form.driving_license_number.trim()) {
      errors.driving_license_number = "Driving licence number is required.";
    }
    validateRequiredFile(
      form.driving_license_document,
      "Driving licence document",
      errors,
      "driving_license_document",
    );
    validateRequiredFile(
      form.vehicle_rc_document,
      "Vehicle RC document",
      errors,
      "vehicle_rc_document",
    );
  }

  validateRequiredFile(
    form.identity_proof_document,
    "Identity proof document",
    errors,
    "identity_proof_document",
  );

  return errors;
}

function validateRequiredFile(file, label, errors, field) {
  if (!file) {
    errors[field] = `${label} is required.`;
    return;
  }
  validateFile(
    file,
    DOCUMENT_EXTENSIONS,
    10 * 1024 * 1024,
    label,
    errors,
    field,
  );
}

function validateFile(file, pattern, maxSize, label, errors, field) {
  if (!pattern.test(file.name)) {
    errors[field] = `${label} has an unsupported file format.`;
  } else if (file.size > maxSize) {
    errors[field] = `${label} must be smaller than ${
      maxSize / (1024 * 1024)
    } MB.`;
  }
}

