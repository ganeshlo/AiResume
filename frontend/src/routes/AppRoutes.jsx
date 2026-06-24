import { lazy, Suspense } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';

import PublicLayout    from '@layouts/PublicLayout.jsx';
import StudentLayout   from '@layouts/StudentLayout.jsx';
import RecruiterLayout from '@layouts/RecruiterLayout.jsx';
import AdminLayout     from '@layouts/AdminLayout.jsx';

import ProtectedRoute           from './ProtectedRoute.jsx';
import RoleRoute                from './RoleRoute.jsx';
import RecruiterOnboardedRoute  from './RecruiterOnboardedRoute.jsx';
import { ROLES }      from '@utils/constants';

// ─── Public ──────────────────────────────────────────────────
const LandingPage  = lazy(() => import('@features/public/pages/LandingPage.jsx'));
const LoginPage    = lazy(() => import('@features/auth/pages/LoginPage.jsx'));
const RegisterPage = lazy(() => import('@features/auth/pages/RegisterPage.jsx'));
const ForbiddenPage = lazy(() => import('@features/public/pages/ForbiddenPage.jsx'));
const NotFoundPage  = lazy(() => import('@features/public/pages/NotFoundPage.jsx'));

// ─── Student ────────────────────────────────────────────────
const StudentDashboard       = lazy(() => import('@features/student/pages/DashboardPage.jsx'));
const StudentProfile         = lazy(() => import('@features/student/pages/ProfilePage.jsx'));
const StudentResume          = lazy(() => import('@features/student/pages/ResumeUploadPage.jsx'));
const StudentResumeDetail    = lazy(() => import('@features/student/pages/ResumeDetailPage.jsx'));
const StudentResumeEditor    = lazy(() => import('@features/student/pages/ResumeEditorPage.jsx'));
const StudentJobs            = lazy(() => import('@features/student/pages/JobsPage.jsx'));
const StudentApplications    = lazy(() => import('@features/student/pages/ApplicationsPage.jsx'));
const StudentRecommendations = lazy(() => import('@features/student/pages/RecommendationsPage.jsx'));
const StudentSavedJobs       = lazy(() => import('@features/student/pages/SavedJobsPage.jsx'));
const StudentJobAlerts       = lazy(() => import('@features/student/pages/JobAlertsPage.jsx'));
const StudentInterviews      = lazy(() => import('@features/student/pages/InterviewsPage.jsx'));

// ─── Recruiter ──────────────────────────────────────────────
const RecruiterOnboarding= lazy(() => import('@features/recruiter/pages/OnboardingPage.jsx'));
const RecruiterDashboard = lazy(() => import('@features/recruiter/pages/DashboardPage.jsx'));
const RecruiterPostJob   = lazy(() => import('@features/recruiter/pages/PostJobPage.jsx'));
const RecruiterManageJobs= lazy(() => import('@features/recruiter/pages/ManageJobsPage.jsx'));
const RecruiterPipeline  = lazy(() => import('@features/recruiter/pages/ApplicationsPipelinePage.jsx'));
const RecruiterCandidates= lazy(() => import('@features/recruiter/pages/RecommendedCandidatesPage.jsx'));

// ─── Admin ──────────────────────────────────────────────────
const AdminDashboard = lazy(() => import('@features/admin/pages/DashboardPage.jsx'));
const AdminUsers     = lazy(() => import('@features/admin/pages/UsersPage.jsx'));
const AdminCompanies = lazy(() => import('@features/admin/pages/CompaniesPage.jsx'));

// ─── Shared ─────────────────────────────────────────────────
const NotificationsPage = lazy(() => import('@features/notifications/NotificationsPage.jsx'));
const NotificationSettingsPage = lazy(() => import('@features/notifications/NotificationSettingsPage.jsx'));
const JobDetailPage     = lazy(() => import('@features/student/pages/JobDetailPage.jsx'));
const ExternalJobDetailPage = lazy(() => import('@features/student/pages/ExternalJobDetailPage.jsx'));

const Loader = () => <div className="text-center p-5">Loading…</div>;

export default function AppRoutes() {
  return (
    <Suspense fallback={<Loader />}>
      <Routes>
        {/* ── PUBLIC ────────────────────────────────────────── */}
        <Route element={<PublicLayout />}>
          <Route path="/"          element={<LandingPage />} />
          <Route path="/login"     element={<LoginPage />} />
          <Route path="/register"  element={<RegisterPage />} />
          <Route path="/forbidden" element={<ForbiddenPage />} />
        </Route>

        {/* ── STUDENT ──────────────────────────────────────── */}
        <Route
          path="/student"
          element={
            <ProtectedRoute>
              <RoleRoute role={ROLES.STUDENT}>
                <StudentLayout />
              </RoleRoute>
            </ProtectedRoute>
          }
        >
          <Route index                  element={<Navigate to="dashboard" replace />} />
          <Route path="dashboard"       element={<StudentDashboard />} />
          <Route path="profile"         element={<StudentProfile />} />
          <Route path="resumes"         element={<StudentResume />} />
          <Route path="resumes/new"     element={<StudentResumeEditor />} />
          <Route path="resumes/:id/edit" element={<StudentResumeEditor />} />
          <Route path="resumes/:id"     element={<StudentResumeDetail />} />
          <Route path="jobs"            element={<StudentJobs />} />
          <Route path="jobs/:id"        element={<JobDetailPage />} />
          <Route path="applications"    element={<StudentApplications />} />
          <Route path="recommendations" element={<StudentRecommendations />} />
          <Route path="saved-jobs"      element={<StudentSavedJobs />} />
          <Route path="job-alerts"      element={<StudentJobAlerts />} />
          <Route path="interviews"      element={<StudentInterviews />} />
          <Route path="external-jobs/:id" element={<ExternalJobDetailPage />} />
          <Route path="notifications"   element={<NotificationsPage />} />
          <Route path="settings"        element={<NotificationSettingsPage />} />
        </Route>

        {/* ── RECRUITER ────────────────────────────────────── */}
        {/* Onboarding lives OUTSIDE the RecruiterLayout so the sidebar doesn't
            show before the user has a company.  It only enforces auth + role. */}
        <Route
          path="/recruiter/onboarding"
          element={
            <ProtectedRoute>
              <RoleRoute role={ROLES.RECRUITER}>
                <RecruiterOnboarding />
              </RoleRoute>
            </ProtectedRoute>
          }
        />
        <Route
          path="/recruiter"
          element={
            <ProtectedRoute>
              <RecruiterOnboardedRoute>
                <RecruiterLayout />
              </RecruiterOnboardedRoute>
            </ProtectedRoute>
          }
        >
          <Route index               element={<Navigate to="dashboard" replace />} />
          <Route path="dashboard"    element={<RecruiterDashboard />} />
          <Route path="jobs"         element={<RecruiterManageJobs />} />
          <Route path="jobs/new"     element={<RecruiterPostJob />} />
          <Route path="pipeline"     element={<RecruiterPipeline />} />
          <Route path="candidates"   element={<RecruiterCandidates />} />
          <Route path="notifications" element={<NotificationsPage />} />
          <Route path="settings"     element={<NotificationSettingsPage />} />
        </Route>

        {/* ── ADMIN ────────────────────────────────────────── */}
        <Route
          path="/admin"
          element={
            <ProtectedRoute>
              <RoleRoute role={ROLES.ADMIN}>
                <AdminLayout />
              </RoleRoute>
            </ProtectedRoute>
          }
        >
          <Route index             element={<Navigate to="dashboard" replace />} />
          <Route path="dashboard"  element={<AdminDashboard />} />
          <Route path="users"      element={<AdminUsers />} />
          <Route path="companies"  element={<AdminCompanies />} />
          <Route path="notifications" element={<NotificationsPage />} />
        </Route>

        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </Suspense>
  );
}
