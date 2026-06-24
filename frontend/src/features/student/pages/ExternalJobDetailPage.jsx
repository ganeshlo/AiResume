import { useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, Spinner, Stack } from 'react-bootstrap';
import { Link, useParams } from 'react-router-dom';

import { externalJobsApi } from '@api/externalJobs.api';
import SaveJobButton from '@components/SaveJobButton.jsx';

const EMPLOYMENT_LABELS = {
  FULL_TIME:      'Full-time',
  PART_TIME:      'Part-time',
  CONTRACT:       'Contract',
  INTERNSHIP:     'Internship',
  APPRENTICESHIP: 'Apprenticeship',
  TEMPORARY:      'Temporary',
};

const EXPERIENCE_LABELS = {
  ENTRY:     'Entry',
  JUNIOR:    'Junior',
  MID:       'Mid',
  SENIOR:    'Senior',
  LEAD:      'Lead',
  EXECUTIVE: 'Executive',
};

function timeAgo(iso) {
  const t = Date.parse(iso);
  if (!t) return '';
  const sec = Math.floor((Date.now() - t) / 1000);
  if (sec < 60)    return 'just now';
  if (sec < 3600)  return `${Math.floor(sec / 60)}m ago`;
  if (sec < 86400) return `${Math.floor(sec / 3600)}h ago`;
  const d = Math.floor(sec / 86400);
  if (d < 7)  return `${d}d ago`;
  if (d < 30) return `${Math.floor(d / 7)}w ago`;
  return new Date(iso).toLocaleDateString();
}

function fmtSalary(min, max, cur) {
  if (!min && !max) return null;
  const c = cur || '';
  const f = (v) => (typeof v === 'number' ? v.toLocaleString() : v);
  if (min && max) return `${c} ${f(min)} – ${f(max)}`.trim();
  return `${c} ${f(min || max)}+`.trim();
}

/**
 * Detail view for a persisted external job posting. Reached from a
 * `external_job.posted` notification (payload.link = /student/external-jobs/:id).
 * Applying opens the source site in a new tab.
 */
export default function ExternalJobDetailPage() {
  const { id } = useParams();
  const [job, setJob]         = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState(null);

  useEffect(() => {
    setLoading(true);
    externalJobsApi.retrieve(id)
      .then((res) => setJob(res.data))
      .catch((err) => setError(
        err.response?.data?.detail || err.response?.data?.error?.message || 'Job not found',
      ))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) return <div className="text-center p-5"><Spinner /></div>;
  if (error) {
    return (
      <Alert variant="warning">
        {error} · <Link to="/student/recommendations">Browse jobs</Link>
      </Alert>
    );
  }
  if (!job) return null;

  const salary = fmtSalary(job.salary_min, job.salary_max, job.salary_currency);

  return (
    <>
      <Link to="/student/recommendations" className="text-decoration-none small">
        &larr; Back to jobs
      </Link>

      <Card className="shadow-sm mt-3">
        <Card.Body>
          <div className="d-flex justify-content-between align-items-start gap-3 flex-wrap">
            <div className="d-flex gap-3">
              {job.company_logo ? (
                <img src={job.company_logo} alt="" width={56} height={56}
                     style={{ objectFit: 'contain', borderRadius: 8 }} />
              ) : (
                <div className="bg-light rounded d-flex align-items-center justify-content-center"
                     style={{ width: 56, height: 56 }}>
                  <i className="bi bi-building text-muted fs-4" />
                </div>
              )}
              <div>
                <h2 className="mb-1">{job.title}</h2>
                <div className="text-muted">
                  <strong>{job.company}</strong>{job.location ? ` · ${job.location}` : ''}
                  {salary && <> · <span className="text-success">{salary}</span></>}
                </div>
                <Stack direction="horizontal" gap={2} className="mt-2 flex-wrap">
                  <Badge bg="dark">{job.source_label}</Badge>
                  {job.is_remote && <Badge bg="info">Remote</Badge>}
                  {job.employment_type && (
                    <Badge bg="primary">{EMPLOYMENT_LABELS[job.employment_type] || job.employment_type}</Badge>
                  )}
                  {job.experience_level && (
                    <Badge bg="secondary">{EXPERIENCE_LABELS[job.experience_level] || job.experience_level}</Badge>
                  )}
                  <Badge bg="light" text="dark">Posted {timeAgo(job.posted_at)}</Badge>
                </Stack>
              </div>
            </div>

            <div className="d-flex flex-column gap-2 flex-shrink-0">
              <Button size="lg" variant="primary" href={job.apply_url}
                      target="_blank" rel="noopener noreferrer">
                <i className="bi bi-box-arrow-up-right me-1" />
                Apply on {job.source_label}
              </Button>
              <SaveJobButton externalJobId={job.id} />
            </div>
          </div>

          {job.tags?.length > 0 && (
            <div className="mt-3">
              {job.tags.map((t) => (
                <Badge key={t} bg="light" text="dark" className="me-1">{t}</Badge>
              ))}
            </div>
          )}
        </Card.Body>
      </Card>

      <Card className="shadow-sm mt-3">
        <Card.Body>
          <h5 className="mb-3">Job description</h5>
          {/* Provider-supplied HTML — sandboxed via iframe srcDoc so no script
              can run inside our SPA origin. */}
          <iframe
            title="job-description"
            srcDoc={`<html><head><base target="_blank"><style>
              body{font-family:system-ui,sans-serif;font-size:14px;line-height:1.5;
                   color:#212529;padding:0 4px;margin:0;}
              a{color:#0d6efd;} img{max-width:100%;}
            </style></head><body>${job.description_html || '<em>No description provided. Use the Apply button to view the full posting.</em>'}</body></html>`}
            sandbox=""
            style={{ width: '100%', height: 600, border: 0 }}
          />
        </Card.Body>
      </Card>

      <div className="text-center my-4">
        <Button size="lg" variant="primary" href={job.apply_url}
                target="_blank" rel="noopener noreferrer">
          <i className="bi bi-box-arrow-up-right me-1" />
          Apply for this job
        </Button>
        <div className="text-muted small mt-2">
          Applications are handled on {job.source_label}.
        </div>
      </div>
    </>
  );
}
