import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { ToastProvider } from './contexts/ToastContext';
import { PublicLayout } from './layouts/PublicLayout';
import { AppLayout } from './layouts/AppLayout';
import { LoadingState } from './components/ui/Primitives';

import { LandingPage } from './pages/public/LandingPage';
import { AboutPage } from './pages/public/AboutPage';
import { FeaturesPage } from './pages/public/FeaturesPage';
import { LoginPage } from './pages/public/LoginPage';
import { RegisterPage } from './pages/public/RegisterPage';
import { ForgotPasswordPage } from './pages/public/ForgotPasswordPage';

import { OverviewPage } from './pages/app/OverviewPage';
import { ProductsPage } from './pages/app/ProductsPage';
import { SalesPage } from './pages/app/SalesPage';
import { InventoryPage } from './pages/app/InventoryPage';
import { ForecastingPage } from './pages/app/ForecastingPage';
import { ProfitPage } from './pages/app/ProfitPage';
import { RecommendationsPage } from './pages/app/RecommendationsPage';
import { SuppliersPage } from './pages/app/SuppliersPage';
import { DatasetsPage } from './pages/app/DatasetsPage';
import { ReportsPage } from './pages/app/ReportsPage';
import { NotificationsPage } from './pages/app/NotificationsPage';
import { UsersPage } from './pages/app/UsersPage';
import { SettingsPage } from './pages/app/SettingsPage';

function ProtectedRoute({ children, roles }: { children: React.ReactNode; roles?: string[] }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="p-10">
        <LoadingState label="Verifying RetailMind session..." />
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  if (roles && user.role_code !== 'super_admin' && !roles.includes(user.role_code)) {
    return <Navigate to="/app" replace />;
  }
  return <>{children}</>;
}

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<PublicLayout />}>
        <Route path="/" element={<LandingPage />} />
        <Route path="/about" element={<AboutPage />} />
        <Route path="/features" element={<FeaturesPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      </Route>

      <Route
        path="/app"
        element={
          <ProtectedRoute>
            <AppLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<OverviewPage />} />
        <Route path="products" element={<ProductsPage />} />
        <Route path="sales" element={<SalesPage />} />
        <Route path="inventory" element={<InventoryPage />} />
        <Route path="forecasting" element={<ForecastingPage />} />
        <Route path="profit" element={<ProfitPage />} />
        <Route path="recommendations" element={<RecommendationsPage />} />
        <Route path="suppliers" element={<SuppliersPage />} />
        <Route path="datasets" element={<DatasetsPage />} />
        <Route path="reports" element={<ReportsPage />} />
        <Route path="notifications" element={<NotificationsPage />} />
        <Route
          path="users"
          element={
            <ProtectedRoute roles={['super_admin', 'store_owner']}>
              <UsersPage />
            </ProtectedRoute>
          }
        />
        <Route path="settings" element={<SettingsPage />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  );
}
