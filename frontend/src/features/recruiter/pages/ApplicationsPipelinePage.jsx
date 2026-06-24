import { useEffect, useMemo, useState } from 'react';
import {
  Alert, Badge, Button, ButtonGroup, Card, Col, Dropdown,
  Form, ListGroup, Offcanvas, Row, Spinner, Stack,
} from 'react-bootstrap';
import { toast } from 'react-toastify';

import { applicationsApi } from '@api/applications.api';
import { resumesApi } from '@api/resumes.api';
import {
  ALLOWED_TRANSITIONS, APPLICATION_STATUS, STATUS_BADGE,
} from '@utils/constants';

const PIPELINE_COLUMNS = [
  APPLICATION_STATUS.APPLIED,
  APPLICATION_STATUS.SCREENING,
  APPLICATION_STATUS.SHORTLISTED,
  APPLICATION_STATUS.INTERVIEW,
  APPLICATION_STATUS.OFFER,
  APPLICATION_STATUS.HIRED,
];

const TERMINAL_COLUMNS = [APPLICATION_STATUS.REJECTED, APPLICATION_STATUS.WITHDRAWN];

const EMPTY_INTERVIEW = {
  scheduled_at: '', duration_minutes: 60, mode: 'Video',
  meeting_link: '', round_name: '', notes: '',
};

export default function ApplicationsPipelinePage() {
  const [apps, setApps]         = useState([]);
  const [loading, setLoading]   = useState(true);
  const [savingId, setSavingId] = useState(null);
  const [showTerminal, setShowTerminal] = useState(false);

  // Candidate detail offcanvas
  const [detail, setDetail]         = useState(null);   // application object
  const [history, setHistory]       = useState([]);
  const [resumeHtml, setResumeHtml] = useState('');
  const [resumeUrl, setResumeUrl]   = useState('');
  const [detailLoading, setDetailLoading] = useState(false);

  // Interview scheduling
  const [interviews, setInterviews] = useState([]);
  const [showIvForm, setShowIvForm] = useState(false);
  const [ivSaving, setIvSaving]     = useState(false);
  const [ivForm, setIvForm]         = useState(EMPTY_INTERVIEW);

  const loadAll = () => {
    setLoading(true);
    applicationsApi.list({ recruiter: true })
      .then((res) => setApps(res.data.results || res.data))
      .catch((e) => toast.error(e?.response?.data?.detail || 'Failed to load applications'))
      .finally(() => setLoading(false));
  };

  useEffect(loadAll, []);

  const columns = useMemo(() => {
    const all = showTerminal ? [...PIPELINE_COLUMNS, ...TERMINAL_COLUMNS] : PIPELINE_COLUMNS;
    return all.map((s) => ({ status: s, items: apps.filter((a) => a.status === s) }));
  }, [apps, showTerminal]);

  // ── Status change ────────────────────────────────────────────────
  const moveTo = async (app, toStatus) => {
    setSavingId(app.id);
    try {
      const { data } = await applicationsApi.changeStatus(app.id, toStatus);
      setApps((prev) => prev.map((x) => (x.id === app.id ? { ...x, ...data } : x)));
      toast.success(`Moved to ${toStatus}`);
      if (detail?.id === app.id) setDetail((d) => ({ ...d, ...data }));
    } catch (e) {
      toast.error(e?.response?.data?.to_status || e?.response?.data?.detail || 'Transition failed');
    } finally {
      setSavingId(null);
    }
  };

  // ── Candidate detail ─────────────────────────────────────────────
  const openDetail = async (app) => {
    setDetail(app);
    setHistory([]);
    setResumeHtml('');
    setResumeUrl('');
    setInterviews([]);
    setShowIvForm(false);
    setIvForm(EMPTY_INTERVIEW);
    setDetailLoading(true);
    try {
      const [hRes, fullRes, ivRes] = await Promise.all([
        applicationsApi.history(app.id),
        applicationsApi.retrieve(app.id),
        applicationsApi.interviews.list(app.id).catch(() => ({ data: [] })),
      ]);
      setHistory(hRes.data);
      setInterviews(ivRes.data.results || ivRes.data || []);
      const full = fullRes.data;
      setDetail((d) => ({ ...d, ...full }));

      const resumeId = full.resume_id || full.resume?.id || full.resume;
      if (resumeId) {
        try {
          const rRes = await resumesApi.retrieve(resumeId);
          const resume = rRes.data;
          if (resume.source === 'BUILT') {
            const html = await resumesApi.renderHtml(resume.id);
            setResumeHtml(html);
          } else if (resume.file_url) {
            setResumeUrl(resume.file_url);
          }
        } catch (_) { /* resume may be unavailable — fine */ }
      }
    } finally {
      setDetailLoading(false);
    }
  };
  const closeDetail = () => setDetail(null);

  const submitInterview = async (e) => {
    e.preventDefault();
    if (!ivForm.scheduled_at) {
      toast.error('Pick a date and time');
      return;
    }
    setIvSaving(true);
    try {
      const payload = {
        ...ivForm,
        scheduled_at: new Date(ivForm.scheduled_at).toISOString(),
        duration_minutes: Number(ivForm.duration_minutes) || 60,
      };
      const { data } = await applicationsApi.interviews.schedule(detail.id, payload);
      setInterviews((prev) => [...prev, data].sort(
        (a, b) => new Date(a.scheduled_at) - new Date(b.scheduled_at),
      ));
      setIvForm(EMPTY_INTERVIEW);
      setShowIvForm(false);
      toast.success('Interview scheduled — candidate notified');
      // Status may have advanced to INTERVIEW; refresh detail + board.
      const fresh = await applicationsApi.retrieve(detail.id);
      setDetail((d) => ({ ...d, ...fresh.data }));
      setApps((prev) => prev.map((x) => (x.id === detail.id ? { ...x, ...fresh.data } : x)));
      applicationsApi.history(detail.id).then((r) => setHistory(r.data)).catch(() => {});
    } catch (err) {
      const data = err?.response?.data;
      toast.error(data?.detail || data?.scheduled_at?.[0] || 'Could not schedule interview');
    } finally {
      setIvSaving(false);
    }
  };

  if (loading) return <div className="text-center p-5"><Spinner /></div>;

  return (
    <>
      <div className="d-flex justify-content-between align-items-center mb-3">
        <h2 className="mb-0">Applications pipeline</h2>
        <Stack direction="horizontal" gap={2}>
          <Form.Check
            type="switch"
            id="show-terminal"
            label="Show rejected / withdrawn"
            checked={showTerminal}
            onChange={(e) => setShowTerminal(e.target.checked)}
          />
          <Button variant="outline-secondary" size="sm" onClick={loadAll}>
            <i className="bi bi-arrow-clockwise" /> Refresh
          </Button>
        </Stack>
      </div>

      {apps.length === 0 ? (
        <Alert variant="light">No applications yet. Publish a job to start receiving candidates.</Alert>
      ) : (
        <Row className="g-3 flex-nowrap" style={{ overflowX: 'auto' }}>
          {columns.map(({ status: col, items }) => (
            <Col key={col} style={{ minWidth: 280 }}>
              <Card className="shadow-sm h-100">
                <Card.Header className="d-flex justify-content-between align-items-center">
                  <strong>{col}</strong>
                  <Badge bg={STATUS_BADGE[col]}>{items.length}</Badge>
                </Card.Header>
                <Card.Body className="p-2" style={{ maxHeight: '70vh', overflowY: 'auto' }}>
                  {items.length === 0 ? (
                    <div className="text-muted text-center small p-3">— empty —</div>
                  ) : items.map((a) => (
                    <CandidateCard
                      key={a.id}
                      app={a}
                      saving={savingId === a.id}
                      onClick={() => openDetail(a)}
                      onMove={(to) => moveTo(a, to)}
                    />
                  ))}
                </Card.Body>
              </Card>
            </Col>
          ))}
        </Row>
      )}

      {/* ── Candidate detail offcanvas ────────────────────────────── */}
      <Offcanvas
        show={!!detail}
        onHide={closeDetail}
        placement="end"
        backdrop="static"
        style={{ width: 'min(720px, 95vw)' }}
      >
        <Offcanvas.Header closeButton>
          <Offcanvas.Title>
            {detail?.student?.full_name || 'Candidate'}
            {detail && (
              <Badge bg={STATUS_BADGE[detail.status]} className="ms-2">{detail.status}</Badge>
            )}
          </Offcanvas.Title>
        </Offcanvas.Header>
        <Offcanvas.Body>
          {!detail ? null : (
            <>
              <div className="text-muted small mb-3">
                <i className="bi bi-envelope me-1" />
                {detail.student?.email || '—'}
                <span className="mx-2">·</span>
                Applied {new Date(detail.created_at).toLocaleString()}
              </div>

              {ALLOWED_TRANSITIONS[detail.status]?.length > 0 && (
                <div className="mb-3">
                  <div className="small text-muted mb-1">Move to:</div>
                  <ButtonGroup>
                    {ALLOWED_TRANSITIONS[detail.status].map((to) => (
                      <Button
                        key={to}
                        size="sm"
                        variant={to === 'REJECTED' ? 'outline-danger' : 'outline-primary'}
                        disabled={savingId === detail.id}
                        onClick={() => moveTo(detail, to)}
                      >
                        {to}
                      </Button>
                    ))}
                  </ButtonGroup>
                </div>
              )}

              <Card className="mb-3">
                <Card.Header className="py-2">
                  <strong>Match score</strong>
                  {detail.match_score != null && (
                    <Badge bg="info" className="ms-2">
                      {Math.round(detail.match_score * 100)}%
                    </Badge>
                  )}
                </Card.Header>
                <Card.Body className="p-2">
                  {detail.score_breakdown ? (
                    <ScoreBreakdown breakdown={detail.score_breakdown} />
                  ) : (
                    <div className="text-muted small">No breakdown available.</div>
                  )}
                </Card.Body>
              </Card>

              <Card className="mb-3">
                <Card.Header className="py-2 d-flex justify-content-between align-items-center">
                  <strong>Interviews</strong>
                  <Button
                    size="sm"
                    variant={showIvForm ? 'outline-secondary' : 'outline-primary'}
                    onClick={() => setShowIvForm((v) => !v)}
                  >
                    <i className={`bi ${showIvForm ? 'bi-x-lg' : 'bi-calendar-plus'} me-1`} />
                    {showIvForm ? 'Cancel' : 'Schedule'}
                  </Button>
                </Card.Header>
                <ListGroup variant="flush">
                  {interviews.length === 0 && !showIvForm ? (
                    <ListGroup.Item className="text-muted small">
                      No interviews scheduled yet.
                    </ListGroup.Item>
                  ) : interviews.map((iv) => {
                    const d = new Date(iv.scheduled_at);
                    return (
                      <ListGroup.Item key={iv.id} className="small">
                        <div className="d-flex justify-content-between">
                          <span className="fw-semibold">
                            {iv.round_name || 'Interview'}
                            {iv.mode && <Badge bg="light" text="dark" className="border ms-2">{iv.mode}</Badge>}
                          </span>
                          <span>{iv.duration_minutes} min</span>
                        </div>
                        <div className="text-muted">
                          <i className="bi bi-calendar-event me-1" />
                          {d.toLocaleString()}
                        </div>
                        {iv.meeting_link && (
                          <a href={iv.meeting_link} target="_blank" rel="noreferrer">
                            <i className="bi bi-camera-video me-1" />{iv.meeting_link}
                          </a>
                        )}
                        {iv.notes && <div className="text-muted">{iv.notes}</div>}
                      </ListGroup.Item>
                    );
                  })}
                </ListGroup>
                {showIvForm && (
                  <Card.Body className="border-top bg-light">
                    <Form onSubmit={submitInterview}>
                      <Row className="g-2">
                        <Col xs={12} md={7}>
                          <Form.Label className="small mb-1">Date &amp; time *</Form.Label>
                          <Form.Control
                            type="datetime-local"
                            size="sm"
                            value={ivForm.scheduled_at}
                            onChange={(e) => setIvForm((f) => ({ ...f, scheduled_at: e.target.value }))}
                            required
                          />
                        </Col>
                        <Col xs={6} md={5}>
                          <Form.Label className="small mb-1">Duration (min)</Form.Label>
                          <Form.Control
                            type="number" min={15} step={15} size="sm"
                            value={ivForm.duration_minutes}
                            onChange={(e) => setIvForm((f) => ({ ...f, duration_minutes: e.target.value }))}
                          />
                        </Col>
                        <Col xs={6} md={6}>
                          <Form.Label className="small mb-1">Round</Form.Label>
                          <Form.Control
                            size="sm" placeholder="e.g. Technical screen"
                            value={ivForm.round_name}
                            onChange={(e) => setIvForm((f) => ({ ...f, round_name: e.target.value }))}
                          />
                        </Col>
                        <Col xs={6} md={6}>
                          <Form.Label className="small mb-1">Mode</Form.Label>
                          <Form.Select
                            size="sm"
                            value={ivForm.mode}
                            onChange={(e) => setIvForm((f) => ({ ...f, mode: e.target.value }))}
                          >
                            <option>Video</option>
                            <option>Phone</option>
                            <option>On-site</option>
                          </Form.Select>
                        </Col>
                        <Col xs={12}>
                          <Form.Label className="small mb-1">Meeting link</Form.Label>
                          <Form.Control
                            type="url" size="sm" placeholder="https://meet.example.com/abc"
                            value={ivForm.meeting_link}
                            onChange={(e) => setIvForm((f) => ({ ...f, meeting_link: e.target.value }))}
                          />
                        </Col>
                        <Col xs={12}>
                          <Form.Label className="small mb-1">Notes</Form.Label>
                          <Form.Control
                            as="textarea" rows={2} size="sm"
                            placeholder="Anything the candidate should know…"
                            value={ivForm.notes}
                            onChange={(e) => setIvForm((f) => ({ ...f, notes: e.target.value }))}
                          />
                        </Col>
                      </Row>
                      <div className="d-flex justify-content-end mt-2">
                        <Button type="submit" size="sm" disabled={ivSaving}>
                          {ivSaving ? <Spinner size="sm" /> : <><i className="bi bi-check2 me-1" />Schedule &amp; notify</>}
                        </Button>
                      </div>
                    </Form>
                  </Card.Body>
                )}
              </Card>

              {detail.cover_letter && (
                <Card className="mb-3">
                  <Card.Header className="py-2"><strong>Cover letter</strong></Card.Header>
                  <Card.Body className="small" style={{ whiteSpace: 'pre-wrap' }}>
                    {detail.cover_letter}
                  </Card.Body>
                </Card>
              )}

              <Card className="mb-3">
                <Card.Header className="py-2"><strong>Resume</strong></Card.Header>
                <Card.Body className="p-0">
                  {detailLoading ? (
                    <div className="text-center p-3"><Spinner size="sm" /></div>
                  ) : resumeHtml ? (
                    <iframe
                      title="resume-preview"
                      srcDoc={resumeHtml}
                      style={{ width: '100%', height: 520, border: 0 }}
                    />
                  ) : resumeUrl ? (
                    <embed src={resumeUrl} type="application/pdf"
                           style={{ width: '100%', height: 520 }} />
                  ) : (
                    <div className="text-muted small p-3">Resume preview unavailable.</div>
                  )}
                </Card.Body>
              </Card>

              <Card>
                <Card.Header className="py-2"><strong>Status history</strong></Card.Header>
                <ListGroup variant="flush">
                  {history.length === 0 ? (
                    <ListGroup.Item className="text-muted small">No transitions yet.</ListGroup.Item>
                  ) : history.map((h) => (
                    <ListGroup.Item key={h.id} className="small">
                      <Badge bg="light" text="dark">{h.from_status || '—'}</Badge>
                      <i className="bi bi-arrow-right mx-2" />
                      <Badge bg={STATUS_BADGE[h.to_status] || 'secondary'}>{h.to_status}</Badge>
                      <span className="text-muted ms-2">
                        {new Date(h.changed_at).toLocaleString()}
                      </span>
                      {h.note && <div className="text-muted">{h.note}</div>}
                    </ListGroup.Item>
                  ))}
                </ListGroup>
              </Card>
            </>
          )}
        </Offcanvas.Body>
      </Offcanvas>
    </>
  );
}

// ───────────────────────────────────────────────────────────────────
function CandidateCard({ app, saving, onClick, onMove }) {
  const transitions = ALLOWED_TRANSITIONS[app.status] || [];

  return (
    <Card
      className="mb-2"
      role="button"
      onClick={onClick}
      style={{ cursor: 'pointer' }}
    >
      <Card.Body className="p-2">
        <div className="d-flex justify-content-between align-items-start">
          <div className="flex-grow-1">
            <div className="fw-semibold small">
              {app.student?.full_name || 'Candidate'}
            </div>
            <div className="text-muted small">{app.job?.title}</div>
            {app.match_score != null && (
              <Badge bg="info" className="mt-1">
                {Math.round(app.match_score * 100)}% match
              </Badge>
            )}
          </div>
          {transitions.length > 0 && (
            <Dropdown onClick={(e) => e.stopPropagation()}>
              <Dropdown.Toggle
                size="sm"
                variant="light"
                disabled={saving}
                className="border-0 py-0 px-1"
              >
                {saving
                  ? <Spinner animation="border" size="sm" />
                  : <i className="bi bi-three-dots-vertical" />}
              </Dropdown.Toggle>
              <Dropdown.Menu>
                {transitions.map((to) => (
                  <Dropdown.Item
                    key={to}
                    onClick={() => onMove(to)}
                    className={to === 'REJECTED' ? 'text-danger' : ''}
                  >
                    <i className="bi bi-arrow-right-circle me-2" />Move to {to}
                  </Dropdown.Item>
                ))}
              </Dropdown.Menu>
            </Dropdown>
          )}
        </div>
      </Card.Body>
    </Card>
  );
}

// ───────────────────────────────────────────────────────────────────
function ScoreBreakdown({ breakdown }) {
  const bars = [
    ['hybrid',   breakdown.hybrid],
    ['semantic', breakdown.semantic],
    ['bm25',     breakdown.bm25],
  ].filter(([, v]) => typeof v === 'number');

  return (
    <div className="small">
      {bars.map(([label, v]) => (
        <div key={label} className="d-flex align-items-center mb-1">
          <div style={{ width: 80 }} className="text-muted text-uppercase">{label}</div>
          <div className="flex-grow-1 bg-light position-relative" style={{ height: 8, borderRadius: 4 }}>
            <div
              className="bg-primary position-absolute top-0 start-0"
              style={{ width: `${Math.round(v * 100)}%`, height: '100%', borderRadius: 4 }}
            />
          </div>
          <div style={{ width: 50 }} className="text-end ms-2">{Math.round(v * 100)}%</div>
        </div>
      ))}
      {Array.isArray(breakdown.top_skills) && breakdown.top_skills.length > 0 && (
        <div className="mt-2">
          <div className="text-muted">Top matching skills:</div>
          {breakdown.top_skills.map((s) => (
            <Badge key={s} bg="success" className="me-1">{s}</Badge>
          ))}
        </div>
      )}
      {Array.isArray(breakdown.missing_skills) && breakdown.missing_skills.length > 0 && (
        <div className="mt-2">
          <div className="text-muted">Missing skills:</div>
          {breakdown.missing_skills.map((s) => (
            <Badge key={s} bg="warning" text="dark" className="me-1">{s}</Badge>
          ))}
        </div>
      )}
    </div>
  );
}
