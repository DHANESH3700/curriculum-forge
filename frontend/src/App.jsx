import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';
import { ProtectedRoute } from './components/ProtectedRoute';
import { AppLayout } from './layouts/AppLayout';
import { LandingPage } from './pages/LandingPage';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { DashboardPage } from './pages/DashboardPage';
import { GeneratorPage } from './pages/GeneratorPage';
import { CurriculaListPage } from './pages/CurriculaListPage';
import { CurriculumDetailPage } from './pages/CurriculumDetailPage';
import { AssistantPage } from './pages/AssistantPage';
import { KnowledgeBasePage } from './pages/KnowledgeBasePage';
import { CurriculumStudioPage } from './pages/CurriculumStudioPage';

function ProtectedPage({ children }) {
  return (
    <ProtectedRoute>
      <AppLayout>{children}</AppLayout>
    </ProtectedRoute>
  );
}

export function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />

            <Route
              path="/dashboard"
              element={
                <ProtectedPage>
                  <DashboardPage />
                </ProtectedPage>
              }
            />
            <Route
              path="/generate"
              element={
                <ProtectedPage>
                  <GeneratorPage />
                </ProtectedPage>
              }
            />
            <Route
              path="/curricula"
              element={
                <ProtectedPage>
                  <CurriculaListPage />
                </ProtectedPage>
              }
            />
            <Route
              path="/curricula/:id"
              element={
                <ProtectedPage>
                  <CurriculumDetailPage />
                </ProtectedPage>
              }
            />
            <Route
              path="/assistant"
              element={
                <ProtectedPage>
                  <AssistantPage />
                </ProtectedPage>
              }
            />
            <Route
              path="/knowledge"
              element={
                <ProtectedPage>
                  <KnowledgeBasePage />
                </ProtectedPage>
              }
            />
            <Route
              path="/studio"
              element={
                <ProtectedPage>
                  <CurriculumStudioPage />
                </ProtectedPage>
              }
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ToastProvider>
  );
}

export default App;
