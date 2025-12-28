import { Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout';
import CompaniesPage from './pages/CompaniesPage';
import CompanyDetailPage from './pages/CompanyDetailPage';
import NotFoundPage from './pages/NotFoundPage';
import AdminLoginPage from './pages/AdminLoginPage';
import AdminDashboardPage from './pages/AdminDashboardPage';
import AdminJobDetailPage from './pages/AdminJobDetailPage';
import { AdminProvider, useAdmin } from './context/AdminContext';
import Loading from './components/Loading';

// Protected route wrapper for admin pages
function ProtectedAdminRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAdmin();

  if (isLoading) {
    return <Loading text="Checking authentication..." />;
  }

  if (!isAuthenticated) {
    return <Navigate to="/admin/login" replace />;
  }

  return <>{children}</>;
}

// Redirect to dashboard if already authenticated
function AdminLoginRoute() {
  const { isAuthenticated, isLoading } = useAdmin();

  if (isLoading) {
    return <Loading text="Checking authentication..." />;
  }

  if (isAuthenticated) {
    return <Navigate to="/admin" replace />;
  }

  return <AdminLoginPage />;
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<Layout />}>
        {/* Public routes */}
        <Route index element={<CompaniesPage />} />
        <Route path="companies" element={<CompaniesPage />} />
        <Route path="companies/:id" element={<CompanyDetailPage />} />

        {/* Admin routes */}
        <Route path="admin/login" element={<AdminLoginRoute />} />
        <Route
          path="admin"
          element={
            <ProtectedAdminRoute>
              <AdminDashboardPage />
            </ProtectedAdminRoute>
          }
        />
        <Route
          path="admin/jobs/:id"
          element={
            <ProtectedAdminRoute>
              <AdminJobDetailPage />
            </ProtectedAdminRoute>
          }
        />

        {/* 404 */}
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}

function App() {
  return (
    <AdminProvider>
      <AppRoutes />
    </AdminProvider>
  );
}

export default App;
