import { APP_NAME } from '@utils/constants';
import DashboardShell from './DashboardShell.jsx';

const links = [
  { to: '/recruiter/dashboard',     label: 'Dashboard',     icon: 'speedometer2', end: true },
  { to: '/recruiter/jobs',          label: 'My Jobs',       icon: 'briefcase' },
  { to: '/recruiter/jobs/new',      label: 'Post a Job',    icon: 'plus-circle' },
  { to: '/recruiter/pipeline',      label: 'Candidates',    icon: 'people' },
  { to: '/recruiter/candidates',    label: 'Find matches',  icon: 'person-badge' },
  { to: '/recruiter/notifications', label: 'Notifications', icon: 'bell' },
  { to: '/recruiter/settings',      label: 'Settings',      icon: 'gear' },
];

export default function RecruiterLayout() {
  return (
    <DashboardShell
      navbarBg="dark"
      brandTo="/recruiter/dashboard"
      brand={<><i className="bi bi-stars me-2" />{APP_NAME} <small className="opacity-75">Recruiter</small></>}
      links={links}
    />
  );
}
