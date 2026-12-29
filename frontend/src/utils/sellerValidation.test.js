import { describe, expect, it } from "vitest";

import { validateSellerRegistrationForm } from "./sellerValidation";


const validForm = {
  full_name: "Test Seller",
  email: "seller@example.com",
  mobile_number: "9876543210",
  password: "StrongPass123!",
  confirm_password: "StrongPass123!",
  business_name: "Test Store",
  business_type: "individual",
  address: "12 Main Road",
  city: "Chennai",
  state: "Tamil Nadu",
  postal_code: "600001",
  gst_number: "",
  business_logo: null,
};

describe("validateSellerRegistrationForm", () => {
  it("accepts a valid seller registration without optional details", () => {
    expect(validateSellerRegistrationForm(validForm)).toEqual({});
  });

  it("validates optional GST and uploaded logo when provided", () => {
    const result = validateSellerRegistrationForm({
      ...validForm,
      gst_number: "not-a-gst-number",
      business_logo: { name: "logo.exe", size: 1000 },
    });

    expect(result.gst_number).toBe("Enter a valid 15-character GST number.");
    expect(result.business_logo).toBe(
      "Business logo must be a JPG, JPEG, or PNG image.",
    );
  });

  it("rejects mismatched passwords and missing business information", () => {
    const result = validateSellerRegistrationForm({
      ...validForm,
      confirm_password: "DifferentPass123!",
      business_name: "",
    });

    expect(result.confirm_password).toBe("Passwords do not match.");
    expect(result.business_name).toBe("Business/store name is required.");
  });
});
