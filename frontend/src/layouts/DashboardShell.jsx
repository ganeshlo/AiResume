import { Suspense } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import { Button, Container, Nav, Navbar, Spinner } from 'react-bootstrap';

import { useAuth } from '@/context/AuthContext.jsx';
import NotificationBell from '@components/NotificationBell.jsx';
import ChatbotWidget from '@components/ChatbotWidget.jsx';

function ContentLoader() {
  return (
    <div className="text-center text-muted py-5">
      <Spinner animation="border" size="sm" className="me-2" />Loading…
    </div>
  );
}

/**
 * Shared dashboard chrome for Student / Recruiter / Admin.
 *
 * The navbar and sidebar stay mounted across navigation (the inner
 * <Suspense> wraps only the <Outlet>), and only the main pane scrolls — so
 * moving between pages feels instant with no shell flash or layout jump.
 *
 * Props:
 *   navbarBg    bootstrap bg variant for the top bar ('primary'|'dark'|'danger')
 *   bellVariant variant for the notification bell (defaults to navbarBg)
 *   brandTo     route the brand links to
 *   brand       JSX rendered inside the brand
 *   links       [{ to, label, icon, end? }]
 */
export default function DashboardShell({
  navbarBg = 'primary',
  bellVariant,
  brandTo = '/',
  brand,
  links = [],
}) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const onLogout = async () => { await logout(); navigate('/login'); };

  return (
    <div className="app-shell">
      <Navbar bg={navbarBg} variant="dark" className="shadow-sm app-navbar">
        <Container fluid>
          <Navbar.Brand as={Link} to={brandTo} className="fw-semibold">
            {brand}
          </Navbar.Brand>
          <Nav className="align-items-center gap-2 flex-row">
            <NotificationBell variant={bellVariant || navbarBg} />
            <span className="text-white-50 d-none d-md-inline text-truncate" style={{ maxWidth: 220 }}>
              {user?.email}
            </span>
            <Button variant="outline-light" size="sm" onClick={onLogout}>Logout</Button>
          </Nav>
        </Container>
      </Navbar>

      <div className="app-body">
        <aside className="app-sidebar border-end bg-white">
          <nav className="d-flex flex-column p-3 gap-1">
            {links.map((l) => (
              <NavLink
                key={l.to}
                to={l.to}
                end={l.end}
                className={({ isActive }) => `app-navlink${isActive ? ' active' : ''}`}
              >
                <i className={`bi bi-${l.icon}`} />
                <span>{l.label}</span>
              </NavLink>
            ))}
          </nav>
        </aside>

        <main className="app-main">
          <Container fluid className="p-4">
            <Suspense fallback={<ContentLoader />}>
              <Outlet />
            </Suspense>
          </Container>
        </main>
      </div>

      <ChatbotWidget />
    </div>
  );
}
