import { useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, Col, Form, Row, Spinner } from 'react-bootstrap';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { toast } from 'react-toastify';

import { jobsApi } from '@api/jobs.api';
import { applicationsApi } from '@api/applications.api';

export default function JobsPage() {
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const [jobs, setJobs]     = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch]   = useState(params.get('search') || '');
  const [applyingId, setApplyingId] = useState(null);

  const fetchJobs = (q = '') => {
    setLoading(true);
    jobsApi.list({ search: q || undefined, status: 'PUBLISHED' })
      .then((res) => setJobs(res.data.results || res.data))
      .finally(() => setLoading(false));
  };

  useEffect(() => { fetchJobs(params.get('search') || ''); }, [params]);

  const onSearch = (e) => {
    e.preventDefault();
    setParams(search ? { search } : {});
  };

  const apply = async (jobId) => {
    setApplyingId(jobId);
    try {
      await applicationsApi.create({ job_id: jobId });
      toast.success('Application submitted!');
    } catch (err) {
      const apiErr = err.response?.data?.error;
      const details = apiErr?.details;
      // No resume on file → push the user to upload one.
      const noResume = Array.isArray(details)
        ? details.some((d) => d.field === 'resume')
        : details?.resume;
      if (noResume) {
        toast.error('Upload a résumé before applying.');
        navigate('/student/resumes');
      } else {
        toast.error(apiErr?.message || err.response?.data?.detail || 'Failed to apply.');
      }
    } finally {
      setApplyingId(null);
    }
  };

  return (
    <>
      <h2 className="mb-4">Open positions</h2>
      <Form onSubmit={onSearch} className="mb-4">
        <Row className="g-2">
          <Col md><Form.Control placeholder="Search title, skill, company…"
            value={search} onChange={(e) => setSearch(e.target.value)} /></Col>
          <Col xs="auto"><Button type="submit">Search</Button></Col>
        </Row>
      </Form>

      {loading ? <div className="text-center p-5"><Spinner /></div> : jobs.length === 0 ? (
        <Alert variant="light">No matching jobs found.</Alert>
      ) : (
        <Row className="g-3">
          {jobs.map((job) => (
            <Col md={6} key={job.id}>
              <Card className="shadow-sm h-100">
                <Card.Body>
                  <div className="d-flex justify-content-between align-items-start">
                    <div>
                      <Card.Title className="mb-1">
                        <Link to={`/student/jobs/${job.id}`}>{job.title}</Link>
                      </Card.Title>
                      <div className="text-muted small">
                        {job.company?.name || 'Company'} · {job.location || 'Remote'}
                      </div>
                    </div>
                    {(job.employment_type || job.job_type) && (
                      <Badge bg="primary">{job.employment_type || job.job_type}</Badge>
                    )}
                  </div>
                  <p className="mt-3 text-muted small" style={{
                    display: '-webkit-box', WebkitLineClamp: 3, WebkitBoxOrient: 'vertical',
                    overflow: 'hidden',
                  }}>{job.description}</p>
                  <Button size="sm" onClick={() => apply(job.id)}
                    disabled={applyingId === job.id}>
                    {applyingId === job.id ? 'Applying…' : 'Apply'}
                  </Button>
                </Card.Body>
              </Card>
            </Col>
          ))}
        </Row>
      )}
    </>
  );
}
