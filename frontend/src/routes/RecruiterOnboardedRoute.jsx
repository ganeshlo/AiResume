import { Navigate } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext.jsx';
import { ROLES } from '@utils/constants';

/**
 * Guards recruiter-only pages.  If the recruiter hasn\u2019t completed the
 * onboarding wizard yet (no RecruiterProfile → `onboarded: false`),
 * bounce them to /recruiter/onboarding.  This is the layer that sits
 * between ProtectedRoute and the actual recruiter layout.
 */
export default function RecruiterOnboardedRoute({ children }) {
  const { user } = useAuth();
  if (!user) return <Navigate to="/login" replace />;
  if (user.role !== ROLES.RECRUITER) return <Navigate to="/forbidden" replace />;
  if (user.onboarded === false) return <Navigate to="/recruiter/onboarding" replace />;
  return children;
}
