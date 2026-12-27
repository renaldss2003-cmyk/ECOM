import { Navigate, Route, Routes } from "react-router-dom";

import RegisterDeliveryPartnerPage from "./pages/RegisterDeliveryPartnerPage";


export default function App() {
  return (
    <Routes>
      <Route path="/register" element={<RegisterDeliveryPartnerPage />} />
      <Route path="*" element={<Navigate to="/register" replace />} />
    </Routes>
  );
}

