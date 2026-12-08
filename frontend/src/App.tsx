import { Navigate, Route, Routes } from 'react-router-dom'
import { AppShell } from '@/components/layouts/AppShell'
import { PublicLayout } from '@/components/layouts/PublicLayout'
import { ProtectedRoute } from '@/features/auth/ProtectedRoute'
import { HomePage } from '@/pages/HomePage'
import { NotFoundPage } from '@/pages/NotFoundPage'
import { LoginPage } from '@/pages/auth/LoginPage'
import { RegisterPage } from '@/pages/auth/RegisterPage'
import { RecommendationsPage } from '@/pages/dashboard/RecommendationsPage'
import { OnboardingPage } from '@/pages/onboarding/OnboardingPage'
import { PaperDetailPage } from '@/pages/papers/PaperDetailPage'

export default function App() {
  return (
    <Routes>
      <Route element={<PublicLayout />}>
        <Route index element={<HomePage />} />
      </Route>

      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      <Route element={<ProtectedRoute />}>
        <Route path="/onboarding" element={<OnboardingPage />} />

        <Route path="/app" element={<AppShell />}>
          <Route index element={<Navigate to="/app/recommendations" replace />} />
          <Route path="recommendations" element={<RecommendationsPage />} />
          <Route path="papers/:id" element={<PaperDetailPage />} />
          <Route
            path="papers"
            element={<Navigate to="/app/recommendations" replace />}
          />
          <Route
            path="favorites"
            element={<Navigate to="/app/recommendations" replace />}
          />
          <Route
            path="profile"
            element={<Navigate to="/app/recommendations" replace />}
          />
        </Route>
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  )
}
