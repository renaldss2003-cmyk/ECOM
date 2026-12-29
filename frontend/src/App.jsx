import { Navigate, Route, Routes } from "react-router-dom";

import DeliveryPartnerDashboardPage from "./pages/DeliveryPartnerDashboardPage";
import LoginDeliveryPartnerPage from "./pages/LoginDeliveryPartnerPage";
import OrderTrackingPage from "./pages/OrderTrackingPage";
import RegisterDeliveryPartnerPage from "./pages/RegisterDeliveryPartnerPage";
import { hasDeliveryPartnerAuth } from "./services/api";

function ProtectedRoute({ children }) {
  return hasDeliveryPartnerAuth() ? children : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/register" element={<RegisterDeliveryPartnerPage />} />
      <Route path="/login" element={<LoginDeliveryPartnerPage />} />
      <Route path="/track/:trackingToken" element={<OrderTrackingPage />} />
      <Route
        path="/dashboard"
        element={
          <ProtectedRoute>
            <DeliveryPartnerDashboardPage />
          </ProtectedRoute>
        }
      />
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  );
}

