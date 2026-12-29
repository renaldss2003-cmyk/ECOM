import { Navigate, Route, Routes } from "react-router-dom";

import RegisterDeliveryPartnerPage from "./pages/RegisterDeliveryPartnerPage";
import SellerRegistrationPage from "./pages/SellerRegistrationPage";


export default function App() {
  return (
    <Routes>
      <Route path="/register" element={<RegisterDeliveryPartnerPage />} />
      <Route path="/seller/register" element={<SellerRegistrationPage />} />
      <Route path="*" element={<Navigate to="/register" replace />} />
    </Routes>
  );
}

