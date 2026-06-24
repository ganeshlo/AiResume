import { useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, Col, Row, Spinner } from 'react-bootstrap';
import { Link, useParams } from 'react-router-dom';

import { jobsApi } from '@api/jobs.api';
import ApplyModal from '@components/ApplyModal.jsx';
import SaveJobButton from '@components/SaveJobButton.jsx';

export default function JobDetailPage() {
  const { id }    = useParams();
  const [job, setJob]       = useState(null);
  const [loading, setLoad]  = useState(true);
  const [error, setError]   = useState(null);
  const [applied, setApplied] = useState(false);
  const [showApply, setShowApply] = useState(false);

  useEffect(() => {
    setLoad(true);
    jobsApi.retrieve(id)
      .then((res) => setJob(res.data))
      .catch((err) => setError(err.response?.data?.error?.message || 'Job not found'))
      .finally(() => setLoad(false));
  }, [id]);

  if (loading) return <div className="text-center p-5"><Spinner /></div>;
  if (error)   return <Alert variant="warning">{error} · <Link to="/student/jobs">Back</Link></Alert>;
  if (!job)    return null;

  // Render lists nicely whether the API returns string or array
  const Bulleted = ({ value }) => {
    if (!value) return null;
    const items = Array.isArray(value) ? value
      : String(value).split('\n').map((s) => s.replace(/^[-•*]\s*/, '').trim()).filter(Boolean);
    if (items.length === 0) return null;
    return (
      <ul className="mb-0">
        {items.map((line, i) => <li key={i}>{line}</li>)}
      </ul>
    );
  };

  return (
    <>
      <Link to="/student/jobs" className="text-decoration-none small">&larr; Back to jobs</Link>

      <Card className="shadow-sm mt-3">
        <Card.Body>
          <div className="d-flex justify-content-between align-items-start">
            <div>
              <h2 className="mb-1">{job.title}</h2>
              <div className="text-muted">
                {job.company?.name || 'Company'} · {job.location || 'Remote'}
              </div>
              <div className="mt-2 d-flex gap-2 flex-wrap">
                {job.employment_type && <Badge bg="primary">{job.employment_type}</Badge>}
                {job.experience_level && <Badge bg="info">{job.experience_level}</Badge>}
                {job.is_remote && <Badge bg="success">Remote</Badge>}
                {job.salary_min && job.salary_max && (
                  <Badge bg="secondary">
                    {job.salary_currency || '$'}{job.salary_min} – {job.salary_max}
                  </Badge>
                )}
              </div>
            </div>
            <div className="d-flex flex-column gap-2 flex-shrink-0">
              <Button size="lg" onClick={() => setShowApply(true)} disabled={applied}>
                {applied ? 'Applied ✓' : 'Apply now'}
              </Button>
              <SaveJobButton jobId={job.id} />
            </div>
          </div>
        </Card.Body>
      </Card>

      <Row className="g-3 mt-2">
        <Col md={8}>
          <Card className="shadow-sm">
            <Card.Body>
              <h5>Description</h5>
              <div style={{ whiteSpace: 'pre-wrap' }}>{job.description || '—'}</div>

              {job.responsibilities && (
                <>
                  <h5 className="mt-4">Responsibilities</h5>
                  <Bulleted value={job.responsibilities} />
                </>
              )}

              {job.requirements && (
                <>
                  <h5 className="mt-4">Requirements</h5>
                  <Bulleted value={job.requirements} />
                </>
              )}

              {job.nice_to_have && (
                <>
                  <h5 className="mt-4">Nice to have</h5>
                  <Bulleted value={job.nice_to_have} />
                </>
              )}
            </Card.Body>
          </Card>
        </Col>
        <Col md={4}>
          <Card className="shadow-sm">
            <Card.Header><strong>About the company</strong></Card.Header>
            <Card.Body>
              <div className="fw-semibold">{job.company?.name || '—'}</div>
              {job.company?.industry && (
                <div className="text-muted small">{job.company.industry}</div>
              )}
              {job.company?.headquarters && (
                <div className="text-muted small">{job.company.headquarters}</div>
              )}
              {job.company?.website && (
                <a href={job.company.website} target="_blank" rel="noreferrer" className="small">
                  {job.company.website}
                </a>
              )}
            </Card.Body>
          </Card>

          {Array.isArray(job.required_skills) && job.required_skills.length > 0 && (
            <Card className="shadow-sm mt-3">
              <Card.Header><strong>Skills</strong></Card.Header>
              <Card.Body className="d-flex flex-wrap gap-1">
                {job.required_skills.map((s) => (
                  <Badge key={s} bg="light" text="dark" className="border">{s}</Badge>
                ))}
              </Card.Body>
            </Card>
          )}
        </Col>
      </Row>

      <ApplyModal
        show={showApply}
        onHide={() => setShowApply(false)}
        job={job}
        onApplied={() => setApplied(true)}
      />
    </>
  );
}
