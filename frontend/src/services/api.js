import axios from "axios";


const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api",
  headers: {
    Accept: "application/json",
  },
});

const publicApi = axios.create({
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

export function updateDeliveryPartnerProfile(formData) {
  return api.patch("/delivery-partners/profile/", formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
  });
}

export function getDeliveryPartnerOrders() {
  return api.get("/delivery-partners/orders/");
}

export function updateDeliveryPartnerOrderStatus(orderId, status) {
  return api.patch(`/delivery-partners/orders/${orderId}/status/`, { status });
}

export function updateDeliveryPartnerOrderLocation(orderId, latitude, longitude) {
  return api.patch(`/delivery-partners/orders/${orderId}/location/`, {
    latitude,
    longitude,
  });
}

export function getPublicOrderTracking(trackingToken) {
  return publicApi.get(
    `/delivery-partners/track/${encodeURIComponent(trackingToken)}/`,
  );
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

