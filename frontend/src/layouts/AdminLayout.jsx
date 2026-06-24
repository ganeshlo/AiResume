import { APP_NAME } from '@utils/constants';
import DashboardShell from './DashboardShell.jsx';

const links = [
  { to: '/admin/dashboard',     label: 'Overview',      icon: 'speedometer2', end: true },
  { to: '/admin/users',         label: 'Users',         icon: 'people' },
  { to: '/admin/companies',     label: 'Companies',     icon: 'building' },
  { to: '/admin/notifications', label: 'Notifications', icon: 'bell' },
];

export default function AdminLayout() {
  return (
    <DashboardShell
      navbarBg="danger"
      brandTo="/admin/dashboard"
      brand={<><i className="bi bi-shield-lock me-2" />{APP_NAME} <small className="opacity-75">Admin</small></>}
      links={links}
    />
  );
}
