import { useEffect, useState } from 'react';
import { Card, ListGroup, Spinner } from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';

import { notificationsApi } from '@api/notifications.api';

const ICON = {
  'application.created':            'person-plus',
  'application.status.screening':   'search',
  'application.status.shortlisted': 'bookmark-star',
  'application.status.interview':   'camera-video',
  'application.status.offer':       'trophy',
  'application.status.hired':       'check-circle',
  'application.status.rejected':    'x-circle',
  'company.verified':               'patch-check',
  'job.posted':                     'briefcase',
  'external_job.posted':            'globe2',
  'job.alert':                      'funnel',
  'interview.scheduled':            'calendar-event',
};

/** Recent-activity list backed by the notifications feed. */
export default function ActivityFeed({ limit = 6 }) {
  const [items, setItems] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    notificationsApi.list({ page_size: limit })
      .then((r) => setItems(r.data.results || r.data))
      .catch(() => setItems([]));
  }, [limit]);

  return (
    <Card className="shadow-sm h-100">
      <Card.Header className="bg-white fw-semibold">Recent activity</Card.Header>
      {items == null ? (
        <Card.Body className="text-center text-muted py-4"><Spinner size="sm" /></Card.Body>
      ) : items.length === 0 ? (
        <Card.Body className="text-muted small">No activity yet.</Card.Body>
      ) : (
        <ListGroup variant="flush">
          {items.map((n) => (
            <ListGroup.Item
              key={n.id}
              action={!!n.payload?.link}
              onClick={() => n.payload?.link && navigate(n.payload.link)}
              className="d-flex gap-2 align-items-start"
            >
              <i className={`bi bi-${ICON[n.type] || 'bell'} text-primary mt-1`} />
              <div className="flex-grow-1 min-width-0">
                <div className="small fw-semibold text-truncate">{n.title}</div>
                <div className="text-muted" style={{ fontSize: 12 }}>
                  {new Date(n.created_at).toLocaleString()}
                </div>
              </div>
              {!n.read_at && <span className="text-primary">●</span>}
            </ListGroup.Item>
          ))}
        </ListGroup>
      )}
    </Card>
  );
}
