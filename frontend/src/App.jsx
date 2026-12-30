import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { FilterProvider } from './context/FilterContext';
import { LoadingState } from './components/UI';
import AppLayout from './layouts/AppLayout';
import LoginPage from './pages/LoginPage';
import DashboardPage from './pages/DashboardPage';
import StudentsPage from './pages/StudentsPage';
import UploadResultsPage from './pages/UploadResultsPage';
import ResultAnalysisPage from './pages/ResultAnalysisPage';
import SubjectAnalysisPage from './pages/SubjectAnalysisPage';
import SemesterComparisonPage from './pages/SemesterComparisonPage';
import BacklogAnalysisPage from './pages/BacklogAnalysisPage';
import TopperAnalysisPage from './pages/TopperAnalysisPage';
import ReportsPage from './pages/ReportsPage';
import SettingsPage from './pages/SettingsPage';

function ProtectedRoute({ children, adminOnly = false }) {
  const { user, loading, isAdmin } = useAuth();
  if (loading) return <div className="min-h-screen flex items-center justify-center p-6"><LoadingState label="Checking session..." /></div>;
  if (!user) return <Navigate to="/login" replace />;
  if (adminOnly && !isAdmin) return <Navigate to="/" replace />;
  return children;
}

export default function App() {
  return (
    <AuthProvider>
      <FilterProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route
              path="/"
              element={
                <ProtectedRoute>
                  <AppLayout />
                </ProtectedRoute>
              }
            >
              <Route index element={<DashboardPage />} />
              <Route path="students" element={<ProtectedRoute adminOnly><StudentsPage /></ProtectedRoute>} />
              <Route path="upload" element={<ProtectedRoute adminOnly><UploadResultsPage /></ProtectedRoute>} />
              <Route path="results" element={<ResultAnalysisPage />} />
              <Route path="subjects" element={<SubjectAnalysisPage />} />
              <Route path="semesters" element={<SemesterComparisonPage />} />
              <Route path="backlogs" element={<BacklogAnalysisPage />} />
              <Route path="toppers" element={<ProtectedRoute adminOnly><TopperAnalysisPage /></ProtectedRoute>} />
              <Route path="reports" element={<ReportsPage />} />
              <Route path="settings" element={<SettingsPage />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </FilterProvider>
    </AuthProvider>
  );
}
