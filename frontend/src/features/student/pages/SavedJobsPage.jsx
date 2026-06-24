import { useCallback, useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, Spinner, Stack } from 'react-bootstrap';
import { Link } from 'react-router-dom';
import { toast } from 'react-toastify';

import { alertsApi } from '@api/alerts.api';

export default function SavedJobsPage() {
  const [items, setItems] = useState(null);

  const refresh = useCallback(() => {
    setItems(null);
    alertsApi.saved.list()
      .then((r) => setItems(r.data.results || r.data))
      .catch(() => setItems([]));
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  const remove = async (id) => {
    try {
      await alertsApi.saved.remove(id);
      setItems((rows) => rows.filter((i) => i.id !== id));
      toast.info('Removed from saved jobs');
    } catch {
      toast.error('Could not remove');
    }
  };

  if (items == null) return <div className="text-center p-5"><Spinner /></div>;

  return (
    <>
      <h2 className="mb-1">Saved jobs</h2>
      <p className="text-muted">Bookmarked roles you can revisit and apply to later.</p>

      {items.length === 0 ? (
        <Alert variant="light" className="border">
          <i className="bi bi-bookmark me-2" />
          No saved jobs yet. Tap <strong>Save</strong> on any job to bookmark it here.
        </Alert>
      ) : (
        <Stack gap={3}>
          {items.map((s) => {
            const t = s.target || {};
            const internal = s.kind === 'internal';
            return (
              <Card key={s.id} className="shadow-sm">
                <Card.Body className="d-flex justify-content-between align-items-start gap-3">
                  <div className="min-width-0">
                    <Badge
                      bg={internal ? 'primary' : 'secondary'}
                      className="text-uppercase mb-2"
                      style={{ fontSize: 10, letterSpacing: '.04em' }}
                    >
                      {internal ? 'Internal' : (t.source || 'External')}
                    </Badge>
                    <Link to={t.link} className="h5 d-block text-decoration-none mb-1">
                      {t.title || 'Untitled role'}
                    </Link>
                    <div className="text-muted small">
                      {[t.company, t.location].filter(Boolean).join(' · ') || '—'}
                    </div>
                  </div>
                  <div className="d-flex flex-column gap-2 flex-shrink-0">
                    <Button as={Link} to={t.link} size="sm" variant="outline-primary">
                      View
                    </Button>
                    <Button size="sm" variant="outline-danger" onClick={() => remove(s.id)}>
                      Remove
                    </Button>
                  </div>
                </Card.Body>
              </Card>
            );
          })}
        </Stack>
      )}
    </>
  );
}
