import { useCallback, useEffect, useMemo, useState } from 'react';
import { Alert, Badge, Button, Card, Col, Form, ProgressBar, Row, Spinner, Stack } from 'react-bootstrap';
import { Link, useSearchParams } from 'react-router-dom';
import { toast } from 'react-toastify';

import { jobsApi } from '@api/jobs.api';

/* Transparent, bias-aware breakdown — the same signals the ranker uses. */
const SIGNALS = [
  ['semantic_similarity', 'Semantic'],
  ['skill_overlap',       'Skills'],
  ['experience_match',    'Experience'],
  ['education_match',     'Education'],
  ['location_match',      'Location'],
];

const pct = (v) => Math.round((v || 0) * 100);

function scoreVariant(p) {
  if (p >= 75) return 'success';
  if (p >= 50) return 'primary';
  if (p >= 30) return 'warning';
  return 'secondary';
}

function initials(f, l) {
  return (`${(f || '').charAt(0)}${(l || '').charAt(0)}`).toUpperCase() || '?';
}

function CandidateCard({ c }) {
  const p = pct(c.score);
  const meta = [
    c.location,
    c.years_experience ? `${c.years_experience} yrs exp` : null,
    c.education,
  ].filter(Boolean).join(' · ');

  return (
    <Card className="shadow-sm">
      <Card.Body>
        <div className="d-flex gap-3">
          <div className="flex-shrink-0">
            {c.avatar_url ? (
              <img src={c.avatar_url} alt="" width={52} height={52}
                   style={{ objectFit: 'cover', borderRadius: '50%' }} />
            ) : (
              <div className="rounded-circle d-flex align-items-center justify-content-center fw-semibold"
                   style={{ width: 52, height: 52, background: 'var(--bs-primary-bg-subtle)', color: 'var(--bs-primary)' }}>
                {initials(c.first_name, c.last_name)}
              </div>
            )}
          </div>

          <div className="flex-grow-1 min-width-0">
            <div className="d-flex justify-content-between align-items-start gap-2">
              <div className="min-width-0">
                <div className="fw-semibold d-flex align-items-center gap-2">
                  {c.first_name} {c.last_name}
                  {c.applied && <Badge bg="success" pill>Applied</Badge>}
                </div>
                {c.headline && <div className="text-muted small text-truncate">{c.headline}</div>}
                {meta && <div className="text-muted small">{meta}</div>}
              </div>
              <div className="text-end flex-shrink-0">
                <div className={`h4 mb-0 text-${scoreVariant(p)}`}>{p}%</div>
                <div className="text-muted" style={{ fontSize: 11 }}>match</div>
              </div>
            </div>

            {c.skills?.length > 0 && (
              <div className="mt-2 d-flex flex-wrap gap-1">
                {c.skills.map((s) => (
                  <Badge key={s} bg="light" text="dark" className="border fw-normal">{s}</Badge>
                ))}
              </div>
            )}

            <div className="mt-3">
              {SIGNALS.map(([key, label]) => {
                const v = pct(c.breakdown?.[key]);
                return (
                  <div key={key} className="d-flex align-items-center gap-2 mb-1">
                    <div className="text-muted small" style={{ width: 84 }}>{label}</div>
                    <ProgressBar now={v} variant={scoreVariant(v)} className="flex-grow-1" style={{ height: 6 }} />
                    <div className="text-muted small text-end" style={{ width: 34 }}>{v}%</div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </Card.Body>
    </Card>
  );
}

export default function RecommendedCandidatesPage() {
  const [params, setParams] = useSearchParams();
  const [jobs, setJobs]     = useState(null);
  const [jobId, setJobId]   = useState(params.get('job') || '');
  const [cands, setCands]   = useState(null);
  const [loading, setLoad]  = useState(false);

  // Load this recruiter's jobs and pick a sensible default.
  useEffect(() => {
    jobsApi.list({ mine: true })
      .then((r) => {
        const list = r.data.results || r.data;
        setJobs(list);
        setJobId((cur) => {
          if (cur && list.some((j) => j.id === cur)) return cur;
          const preferred = list.find((j) => j.status === 'PUBLISHED') || list[0];
          return preferred ? preferred.id : '';
        });
      })
      .catch(() => setJobs([]));
  }, []);

  const load = useCallback((id) => {
    if (!id) return;
    setLoad(true);
    setCands(null);
    jobsApi.candidates(id)
      .then((r) => setCands(r.data.results || r.data))
      .catch((err) => {
        toast.error(err.response?.data?.error?.message || 'Failed to load candidates');
        setCands([]);
      })
      .finally(() => setLoad(false));
  }, []);

  useEffect(() => {
    if (!jobId) return;
    load(jobId);
    setParams((p) => { p.set('job', jobId); return p; }, { replace: true });
  }, [jobId, load, setParams]);

  const selectedJob = useMemo(() => jobs?.find((j) => j.id === jobId), [jobs, jobId]);

  if (jobs == null) return <div className="text-center p-5"><Spinner /></div>;

  return (
    <>
      <div className="d-flex justify-content-between align-items-center mb-1 flex-wrap gap-2">
        <h2 className="mb-0">Recommended candidates</h2>
        <Button variant="outline-secondary" size="sm" onClick={() => load(jobId)} disabled={!jobId || loading}>
          <i className="bi bi-arrow-clockwise me-1" />Refresh
        </Button>
      </div>
      <p className="text-muted">
        AI-ranked matches from the talent pool, with a transparent score breakdown for every candidate.
      </p>

      {jobs.length === 0 ? (
        <Alert variant="light" className="border">
          You haven&rsquo;t posted any jobs yet. <Link to="/recruiter/jobs/new">Post a job</Link> to see matching candidates.
        </Alert>
      ) : (
        <>
          <Card className="shadow-sm mb-4">
            <Card.Body>
              <Form.Group as={Row} className="align-items-center">
                <Form.Label column sm="auto" className="fw-semibold mb-0">Job</Form.Label>
                <Col>
                  <Form.Select value={jobId} onChange={(e) => setJobId(e.target.value)}>
                    {jobs.map((j) => (
                      <option key={j.id} value={j.id}>
                        {j.title}{j.status !== 'PUBLISHED' ? `  (${j.status})` : ''}
                      </option>
                    ))}
                  </Form.Select>
                </Col>
              </Form.Group>
            </Card.Body>
          </Card>

          {loading ? (
            <div className="text-center p-5"><Spinner /></div>
          ) : cands == null ? null : cands.length === 0 ? (
            <Alert variant="light" className="border">
              <i className="bi bi-people me-2" />
              No matching candidates yet. Matches appear once students with résumés align with this role
              {selectedJob && selectedJob.status !== 'PUBLISHED' ? ' — try publishing the job first.' : '.'}
            </Alert>
          ) : (
            <Stack gap={3}>
              <div className="text-muted small">
                {cands.length} candidate{cands.length === 1 ? '' : 's'} ranked
              </div>
              {cands.map((c) => <CandidateCard key={c.student_id} c={c} />)}
            </Stack>
          )}
        </>
      )}
    </>
  );
}
