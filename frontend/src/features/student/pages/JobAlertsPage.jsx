import { useCallback, useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, Col, Form, Row, Spinner, Stack } from 'react-bootstrap';
import { toast } from 'react-toastify';

import { alertsApi } from '@api/alerts.api';

const EMPLOYMENT = [
  ['', 'Any type'], ['FULL_TIME', 'Full-time'], ['PART_TIME', 'Part-time'],
  ['CONTRACT', 'Contract'], ['INTERNSHIP', 'Internship'], ['TEMPORARY', 'Temporary'],
];
const EXPERIENCE = [
  ['', 'Any level'], ['ENTRY', 'Entry'], ['JUNIOR', 'Junior'], ['MID', 'Mid'],
  ['SENIOR', 'Senior'], ['LEAD', 'Lead'], ['EXECUTIVE', 'Executive'],
];
const SOURCES = [
  ['all', 'Internal + External'], ['internal', 'Internal only'], ['external', 'External only'],
];

const EMPTY = {
  name: '', keywords: '', location: '', employment_type: '',
  experience_level: '', remote_only: false, sources: 'all',
};

export default function JobAlertsPage() {
  const [items, setItems]   = useState(null);
  const [form, setForm]     = useState(EMPTY);
  const [saving, setSaving] = useState(false);

  const refresh = useCallback(() => {
    alertsApi.jobAlerts.list()
      .then((r) => setItems(r.data.results || r.data))
      .catch(() => setItems([]));
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  const set = (k) => (e) =>
    setForm((f) => ({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value }));

  const create = async (e) => {
    e.preventDefault();
    if (!form.keywords.trim() && !form.location.trim()) {
      toast.error('Add some keywords or a location to match on.');
      return;
    }
    setSaving(true);
    try {
      await alertsApi.jobAlerts.create(form);
      toast.success('Alert created — we\u2019ll notify you on new matches');
      setForm(EMPTY);
      refresh();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Could not create alert');
    } finally {
      setSaving(false);
    }
  };

  const toggleActive = async (a) => {
    try {
      await alertsApi.jobAlerts.update(a.id, { is_active: !a.is_active });
      setItems((rows) => rows.map((i) => (i.id === a.id ? { ...i, is_active: !i.is_active } : i)));
    } catch {
      toast.error('Could not update alert');
    }
  };

  const remove = async (id) => {
    try {
      await alertsApi.jobAlerts.remove(id);
      setItems((rows) => rows.filter((i) => i.id !== id));
      toast.info('Alert deleted');
    } catch {
      toast.error('Could not delete alert');
    }
  };

  const summary = (a) =>
    [
      a.keywords && `\u201C${a.keywords}\u201D`,
      a.location,
      EMPLOYMENT.find(([v]) => v === a.employment_type)?.[1],
      EXPERIENCE.find(([v]) => v === a.experience_level)?.[1],
      a.remote_only && 'Remote only',
      a.sources !== 'all' && SOURCES.find(([v]) => v === a.sources)?.[1],
    ].filter(Boolean).join(' \u00B7 ') || 'Any job';

  return (
    <>
      <h2 className="mb-1">Job alerts</h2>
      <p className="text-muted">
        Save a search and we&rsquo;ll notify you the moment a matching job is posted — internal or external.
      </p>

      <Card className="shadow-sm mb-4">
        <Card.Header className="bg-white fw-semibold">Create an alert</Card.Header>
        <Card.Body>
          <Form onSubmit={create}>
            <Row className="g-3">
              <Col md={6}>
                <Form.Label>Name</Form.Label>
                <Form.Control value={form.name} onChange={set('name')} placeholder="e.g. Remote React roles" />
              </Col>
              <Col md={6}>
                <Form.Label>Keywords</Form.Label>
                <Form.Control value={form.keywords} onChange={set('keywords')} placeholder="react, typescript, frontend" />
              </Col>
              <Col md={4}>
                <Form.Label>Location</Form.Label>
                <Form.Control value={form.location} onChange={set('location')} placeholder="Bangalore" />
              </Col>
              <Col md={4}>
                <Form.Label>Type</Form.Label>
                <Form.Select value={form.employment_type} onChange={set('employment_type')}>
                  {EMPLOYMENT.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                </Form.Select>
              </Col>
              <Col md={4}>
                <Form.Label>Experience</Form.Label>
                <Form.Select value={form.experience_level} onChange={set('experience_level')}>
                  {EXPERIENCE.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                </Form.Select>
              </Col>
              <Col md={4}>
                <Form.Label>Sources</Form.Label>
                <Form.Select value={form.sources} onChange={set('sources')}>
                  {SOURCES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                </Form.Select>
              </Col>
              <Col md={4} className="d-flex align-items-end">
                <Form.Check type="switch" label="Remote only" checked={form.remote_only} onChange={set('remote_only')} />
              </Col>
              <Col md={4} className="d-flex align-items-end">
                <Button type="submit" disabled={saving}>
                  {saving ? 'Saving…' : 'Create alert'}
                </Button>
              </Col>
            </Row>
          </Form>
        </Card.Body>
      </Card>

      {items == null ? (
        <div className="text-center p-4"><Spinner /></div>
      ) : items.length === 0 ? (
        <Alert variant="light" className="border">
          <i className="bi bi-funnel me-2" />
          No alerts yet. Create one above to start getting matched-job notifications.
        </Alert>
      ) : (
        <Stack gap={3}>
          {items.map((a) => (
            <Card key={a.id} className="shadow-sm">
              <Card.Body className="d-flex justify-content-between align-items-start gap-3">
                <div className="min-width-0">
                  <div className="d-flex align-items-center gap-2 mb-1">
                    <span className="fw-semibold">{a.name || a.keywords || 'Alert'}</span>
                    <Badge bg={a.is_active ? 'success' : 'secondary'}>
                      {a.is_active ? 'Active' : 'Paused'}
                    </Badge>
                  </div>
                  <div className="text-muted small">{summary(a)}</div>
                  {a.last_matched_at && (
                    <div className="text-muted" style={{ fontSize: 12 }}>
                      Last match {new Date(a.last_matched_at).toLocaleString()}
                    </div>
                  )}
                </div>
                <div className="d-flex gap-2 flex-shrink-0">
                  <Button
                    size="sm"
                    variant={a.is_active ? 'outline-secondary' : 'outline-success'}
                    onClick={() => toggleActive(a)}
                  >
                    {a.is_active ? 'Pause' : 'Resume'}
                  </Button>
                  <Button size="sm" variant="outline-danger" onClick={() => remove(a.id)}>
                    Delete
                  </Button>
                </div>
              </Card.Body>
            </Card>
          ))}
        </Stack>
      )}
    </>
  );
}
