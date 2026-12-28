import axios from "axios";


const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api",
  headers: {
    Accept: "application/json",
  },
});

api.interceptors.request.use((config) => {
  const accessToken = localStorage.getItem("deliveryPartnerAccessToken");
  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`;
  }
  return config;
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

export function loginDeliveryPartner(identifier, password) {
  return api.post("/delivery-partners/login/", {
    identifier,
    password,
  });
}

export function getDeliveryPartnerProfile() {
  return api.get("/delivery-partners/profile/");
}

export function saveDeliveryPartnerAuth(data) {
  localStorage.setItem("deliveryPartnerAccessToken", data.access);
  localStorage.setItem("deliveryPartnerRefreshToken", data.refresh);
}

export function clearDeliveryPartnerAuth() {
  localStorage.removeItem("deliveryPartnerAccessToken");
  localStorage.removeItem("deliveryPartnerRefreshToken");
}

export function hasDeliveryPartnerAuth() {
  return Boolean(localStorage.getItem("deliveryPartnerAccessToken"));
}

