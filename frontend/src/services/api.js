import axios from "axios";


const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api",
  headers: {
    Accept: "application/json",
  },
});

export function checkDeliveryPartnerAvailability(params) {
  return api.get("/delivery-partners/check-availability/", { params });
}

export function registerDeliveryPartner(formData) {
  return api.post("/delivery-partners/register/", formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
  });
}

