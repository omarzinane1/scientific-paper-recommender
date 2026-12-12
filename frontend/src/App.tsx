import { Navigate, Route, Routes } from 'react-router-dom'
import { AppShell } from '@/components/layouts/AppShell'
import { PublicLayout } from '@/components/layouts/PublicLayout'
import { AdminRoute } from '@/features/auth/AdminRoute'
import { ProtectedRoute } from '@/features/auth/ProtectedRoute'
import { HomePage } from '@/pages/HomePage'
import { NotFoundPage } from '@/pages/NotFoundPage'
import { AdminExperimentsPage } from '@/pages/admin/AdminExperimentsPage'
import { LoginPage } from '@/pages/auth/LoginPage'
import { RegisterPage } from '@/pages/auth/RegisterPage'
import { RecommendationsPage } from '@/pages/dashboard/RecommendationsPage'
import { FavoritesPage } from '@/pages/favorites/FavoritesPage'
import { OnboardingPage } from '@/pages/onboarding/OnboardingPage'
import { PaperDetailPage } from '@/pages/papers/PaperDetailPage'
import { PapersPage } from '@/pages/papers/PapersPage'
import { ProfilePage } from '@/pages/profile/ProfilePage'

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
          <Route path="papers" element={<PapersPage />} />
          <Route path="papers/:id" element={<PaperDetailPage />} />
          <Route path="favorites" element={<FavoritesPage />} />
          <Route path="profile" element={<ProfilePage />} />
        </Route>

        <Route path="/admin" element={<AdminRoute />}>
          <Route element={<AppShell />}>
            <Route index element={<Navigate to="/admin/experiments" replace />} />
            <Route path="experiments" element={<AdminExperimentsPage />} />
          </Route>
        </Route>
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  )
}
