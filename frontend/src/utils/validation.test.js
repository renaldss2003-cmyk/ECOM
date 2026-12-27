import { describe, expect, it } from "vitest";

import { validateRegistrationForm } from "./validation";


const validForm = {
  full_name: "Test Partner",
  email: "partner@example.com",
  mobile_number: "9876543210",
  password: "StrongPass123!",
  confirm_password: "StrongPass123!",
  address: "12 Main Road",
  city: "Chennai",
  state: "Tamil Nadu",
  profile_photo: { name: "profile.png", size: 1000 },
  vehicle_type: "bike",
  vehicle_registration_number: "TN01AB1234",
  driving_license_number: "DL123456",
  driving_license_document: { name: "license.pdf", size: 1000 },
  vehicle_rc_document: { name: "rc.pdf", size: 1000 },
  identity_proof_document: { name: "identity.pdf", size: 1000 },
};

describe("validateRegistrationForm", () => {
  it("accepts a valid motorized registration", () => {
    expect(validateRegistrationForm(validForm)).toEqual({});
  });

  it("does not require motorized fields for a bicycle", () => {
    const result = validateRegistrationForm({
      ...validForm,
      vehicle_type: "bicycle",
      vehicle_registration_number: "",
      driving_license_number: "",
      driving_license_document: null,
      vehicle_rc_document: null,
    });

    expect(result).toEqual({});
  });

  it("rejects password mismatch", () => {
    const result = validateRegistrationForm({
      ...validForm,
      confirm_password: "Different123!",
    });

    expect(result.confirm_password).toBe("Passwords do not match.");
  });
});

