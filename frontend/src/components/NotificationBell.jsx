import { useCallback, useEffect, useRef, useState } from 'react';
import { Badge, Dropdown } from 'react-bootstrap';
import { Link, useNavigate } from 'react-router-dom';

import { notificationsApi } from '@api/notifications.api';
import { useAuth } from '@/context/AuthContext.jsx';

const POLL_MS = 30_000;

/**
 * Notification bell with unread-count badge and a small dropdown showing the
 * 8 most recent notifications.  Clicking one marks it read and navigates to
 * the payload's link (if any).
 *
 * Props:
 *   variant  -- bootstrap variant for the bell icon color, default 'light'
 */
export default function NotificationBell({ variant = 'light' }) {
  const { user }            = useAuth();
  const navigate            = useNavigate();
  const [items, setItems]   = useState([]);
  const [loading, setLoad]  = useState(false);
  const pollRef             = useRef(null);

  const allLink = user?.role === 'STUDENT'   ? '/student/notifications'
                : user?.role === 'RECRUITER' ? '/recruiter/notifications'
                : user?.role === 'ADMIN'     ? '/admin/notifications'
                : '/';

  const refresh = useCallback(async () => {
    setLoad(true);
    try {
      const res = await notificationsApi.list({ page_size: 8 });
      setItems(res.data.results || res.data);
    } catch {
      // swallow — non-critical
    } finally {
      setLoad(false);
    }
  }, []);

  useEffect(() => {
    refresh();
    pollRef.current = window.setInterval(refresh, POLL_MS);
    return () => window.clearInterval(pollRef.current);
  }, [refresh]);

  const unreadCount = items.filter((n) => !n.read_at).length;

  const onClickItem = async (n) => {
    if (!n.read_at) {
      try { await notificationsApi.markRead(n.id); } catch { /* ignore */ }
    }
    if (n.payload?.link) { navigate(n.payload.link); return; }
    refresh();
  };

  const markAll = async (e) => {
    e.preventDefault();
    try { await notificationsApi.markAllRead(); refresh(); } catch { /* ignore */ }
  };

  return (
    <Dropdown align="end" onToggle={(open) => open && refresh()}>
      <Dropdown.Toggle
        as="button"
        className={`btn btn-${variant} position-relative border-0 bg-transparent`}
        id="notif-bell"
      >
        <i className="bi bi-bell fs-5" />
        {unreadCount > 0 && (
          <Badge bg="danger" pill className="position-absolute top-0 start-100 translate-middle"
                 style={{ fontSize: '.55rem' }}>
            {unreadCount > 9 ? '9+' : unreadCount}
          </Badge>
        )}
      </Dropdown.Toggle>
      <Dropdown.Menu style={{ minWidth: 320, maxWidth: 360 }}>
        <div className="d-flex justify-content-between align-items-center px-3 py-2 border-bottom">
          <strong>Notifications</strong>
          {unreadCount > 0 && (
            <a href="#mark-all" onClick={markAll} className="small text-decoration-none">Mark all read</a>
          )}
        </div>
        {loading && items.length === 0 && (
          <div className="text-center text-muted py-3 small">Loading…</div>
        )}
        {!loading && items.length === 0 && (
          <div className="text-center text-muted py-3 small">You're all caught up 🎉</div>
        )}
        {items.map((n) => (
          <Dropdown.Item
            key={n.id}
            onClick={() => onClickItem(n)}
            className={`text-wrap small py-2 ${n.read_at ? 'text-muted' : 'fw-semibold'}`}
            style={{ whiteSpace: 'normal' }}
          >
            <div className="d-flex justify-content-between">
              <span>{n.title}</span>
              {!n.read_at && <span className="text-primary ms-2">●</span>}
            </div>
            {n.body && <div className="small text-muted">{n.body}</div>}
            <div className="small text-muted">
              {new Date(n.created_at).toLocaleString()}
            </div>
          </Dropdown.Item>
        ))}
        <Dropdown.Divider />
        <Dropdown.Item as={Link} to={allLink} className="text-center small">
          View all
        </Dropdown.Item>
      </Dropdown.Menu>
    </Dropdown>
  );
}
