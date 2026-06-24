import { APP_NAME } from '@utils/constants';
import DashboardShell from './DashboardShell.jsx';

const links = [
  { to: '/student/dashboard',       label: 'Dashboard',     icon: 'speedometer2', end: true },
  { to: '/student/profile',         label: 'Profile',       icon: 'person' },
  { to: '/student/resumes',         label: 'Resumes',       icon: 'file-earmark-text' },
  { to: '/student/jobs',            label: 'Internal jobs', icon: 'briefcase' },
  { to: '/student/recommendations', label: 'Explore jobs',  icon: 'globe' },
  { to: '/student/applications',    label: 'Applications',  icon: 'clipboard-check' },
  { to: '/student/interviews',      label: 'Interviews',    icon: 'calendar-event' },
  { to: '/student/saved-jobs',      label: 'Saved jobs',    icon: 'bookmark' },
  { to: '/student/job-alerts',      label: 'Job alerts',    icon: 'funnel' },
  { to: '/student/notifications',   label: 'Notifications', icon: 'bell' },
  { to: '/student/settings',        label: 'Settings',      icon: 'gear' },
];

export default function StudentLayout() {
  return (
    <DashboardShell
      navbarBg="primary"
      brandTo="/student/dashboard"
      brand={<><i className="bi bi-stars me-2" />{APP_NAME}</>}
      links={links}
    />
  );
}
