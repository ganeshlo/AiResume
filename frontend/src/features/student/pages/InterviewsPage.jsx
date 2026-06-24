import { useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, Spinner, Stack } from 'react-bootstrap';

import { applicationsApi } from '@api/applications.api';

export default function InterviewsPage() {
  const [items, setItems] = useState(null);

  useEffect(() => {
    applicationsApi.interviews.upcoming()
      .then((r) => setItems(r.data.results || r.data))
      .catch(() => setItems([]));
  }, []);

  if (items == null) return <div className="text-center p-5"><Spinner /></div>;

  return (
    <>
      <h2 className="mb-1">Upcoming interviews</h2>
      <p className="text-muted">Interviews recruiters have scheduled with you.</p>

      {items.length === 0 ? (
        <Alert variant="light" className="border">
          <i className="bi bi-calendar-event me-2" />
          No interviews scheduled yet. You&rsquo;ll be notified the moment a recruiter books one.
        </Alert>
      ) : (
        <Stack gap={3}>
          {items.map((iv) => {
            const d = new Date(iv.scheduled_at);
            const det = iv.application_detail || {};
            return (
              <Card key={iv.id} className="shadow-sm">
                <Card.Body className="d-flex justify-content-between gap-3 flex-wrap">
                  <div className="min-width-0">
                    <div className="d-flex align-items-center gap-2 flex-wrap">
                      <span className="h5 mb-0">{det.job_title || 'Interview'}</span>
                      {iv.round_name && <Badge bg="primary">{iv.round_name}</Badge>}
                    </div>
                    {det.company && <div className="text-muted">{det.company}</div>}
                    <div className="mt-2">
                      <i className="bi bi-calendar-event me-2" />
                      {d.toLocaleDateString(undefined, { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' })}
                      {' · '}
                      {d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                      <span className="text-muted">
                        {' · '}{iv.duration_minutes} min{iv.mode ? ` · ${iv.mode}` : ''}
                      </span>
                    </div>
                    {iv.notes && <div className="text-muted small mt-2">{iv.notes}</div>}
                  </div>
                  <div className="d-flex align-items-center">
                    {iv.meeting_link ? (
                      <Button href={iv.meeting_link} target="_blank" rel="noreferrer">
                        <i className="bi bi-camera-video me-1" />Join
                      </Button>
                    ) : (
                      <Badge bg="light" text="dark" className="border">Link to follow</Badge>
                    )}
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
