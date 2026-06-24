import { useCallback, useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, ListGroup, Spinner } from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';
import { toast } from 'react-toastify';

import { notificationsApi } from '@api/notifications.api';

const TYPE_ICON = {
  'application.created':            'bi-person-plus',
  'application.status.screening':   'bi-search',
  'application.status.shortlisted': 'bi-bookmark-star',
  'application.status.interview':   'bi-camera-video',
  'application.status.offer':       'bi-trophy',
  'application.status.hired':       'bi-check-circle',
  'application.status.rejected':    'bi-x-circle',
  'company.verified':               'bi-patch-check',
  'job.posted':                     'bi-briefcase',
  'external_job.posted':            'bi-globe2',
  'job.alert':                      'bi-funnel',
  'interview.scheduled':            'bi-calendar-event',
};

export default function NotificationsPage() {
  const navigate            = useNavigate();
  const [items, setItems]   = useState([]);
  const [loading, setLoad]  = useState(true);

  const refresh = useCallback(async () => {
    setLoad(true);
    try {
      const res = await notificationsApi.list({ page_size: 50 });
      setItems(res.data.results || res.data);
    } catch (err) {
      toast.error(err.response?.data?.error?.message || 'Failed to load notifications');
    } finally {
      setLoad(false);
    }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  const markAllRead = async () => {
    try { await notificationsApi.markAllRead(); toast.success('All marked as read'); refresh(); }
    catch (err) { toast.error(err.response?.data?.error?.message || 'Failed'); }
  };

  const toggleRead = async (n) => {
    if (!n.read_at) {
      try { await notificationsApi.markRead(n.id); }
      catch (err) { toast.error(err.response?.data?.error?.message || 'Failed'); }
    }
    if (n.payload?.link) { navigate(n.payload.link); return; }
    refresh();
  };

  const unreadCount = items.filter((n) => !n.read_at).length;

  if (loading) return <div className="text-center p-5"><Spinner /></div>;

  return (
    <>
      <div className="d-flex justify-content-between align-items-center mb-4">
        <h2 className="mb-0">
          Notifications {unreadCount > 0 && <Badge bg="danger" className="ms-2">{unreadCount} new</Badge>}
        </h2>
        {unreadCount > 0 && (
          <Button variant="outline-primary" size="sm" onClick={markAllRead}>
            Mark all read
          </Button>
        )}
      </div>

      <Card className="shadow-sm">
        <Card.Body className="p-0">
          {items.length === 0 ? (
            <Alert variant="light" className="m-3 mb-0">
              You don't have any notifications yet.
            </Alert>
          ) : (
            <ListGroup variant="flush">
              {items.map((n) => (
                <ListGroup.Item
                  key={n.id}
                  action
                  onClick={() => toggleRead(n)}
                  className={n.read_at ? 'text-muted' : 'bg-light fw-semibold'}
                >
                  <div className="d-flex align-items-start gap-3">
                    <i className={`bi ${TYPE_ICON[n.type] || 'bi-info-circle'} fs-4 mt-1`} />
                    <div className="flex-grow-1">
                      <div className="d-flex justify-content-between">
                        <span>{n.title}</span>
                        <small className="text-muted">
                          {new Date(n.created_at).toLocaleString()}
                        </small>
                      </div>
                      {n.body && <div className="text-muted small mt-1">{n.body}</div>}
                    </div>
                    {!n.read_at && <span className="text-primary">●</span>}
                  </div>
                </ListGroup.Item>
              ))}
            </ListGroup>
          )}
        </Card.Body>
      </Card>
    </>
  );
}
