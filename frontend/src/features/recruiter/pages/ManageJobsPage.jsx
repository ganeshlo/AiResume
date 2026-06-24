import { useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, Spinner, Table } from 'react-bootstrap';
import { Link } from 'react-router-dom';
import { toast } from 'react-toastify';

import { jobsApi } from '@api/jobs.api';

const STATUS_VARIANT = {
  DRAFT:     'secondary',
  PUBLISHED: 'success',
  CLOSED:    'dark',
};

export default function ManageJobsPage() {
  const [jobs, setJobs]       = useState([]);
  const [loading, setLoading] = useState(true);

  const refresh = () => {
    setLoading(true);
    jobsApi.list({ mine: true })
      .then((res) => setJobs(res.data.results || res.data))
      .finally(() => setLoading(false));
  };

  useEffect(() => { refresh(); }, []);

  const publish = async (id) => {
    try {
      await jobsApi.publish(id);
      toast.success('Job published');
      refresh();
    } catch (err) {
      toast.error(err.response?.data?.error?.message || 'Publish failed.');
    }
  };

  const close = async (id) => {
    if (!window.confirm('Close this job? Applicants will no longer be able to apply.')) return;
    try {
      await jobsApi.close(id);
      toast.success('Job closed');
      refresh();
    } catch (err) {
      toast.error(err.response?.data?.error?.message || 'Close failed.');
    }
  };

  if (loading) return <div className="text-center p-5"><Spinner /></div>;

  return (
    <>
      <div className="d-flex justify-content-between align-items-center mb-4">
        <h2 className="mb-0">My job posts</h2>
        <Link className="btn btn-primary" to="/recruiter/jobs/new">+ New job</Link>
      </div>
      <Card className="shadow-sm">
        <Card.Body className="p-0">
          {jobs.length === 0 ? (
            <Alert variant="light" className="m-3 mb-0">You haven't posted any jobs yet.</Alert>
          ) : (
            <Table responsive hover className="mb-0">
              <thead>
                <tr>
                  <th>Title</th>
                  <th>Location</th>
                  <th>Status</th>
                  <th>Applicants</th>
                  <th>Created</th>
                  <th className="text-end">Actions</th>
                </tr>
              </thead>
              <tbody>
                {jobs.map((j) => (
                  <tr key={j.id}>
                    <td>{j.title}</td>
                    <td>{j.location || '—'}</td>
                    <td><Badge bg={STATUS_VARIANT[j.status] || 'secondary'}>{j.status}</Badge></td>
                    <td>{j.applications_count ?? 0}</td>
                    <td>{new Date(j.created_at).toLocaleDateString()}</td>
                    <td className="text-end">
                      <Button as={Link} to={`/recruiter/candidates?job=${j.id}`} size="sm"
                        variant="outline-primary" className="me-2">
                        <i className="bi bi-person-badge me-1" />Matches
                      </Button>
                      {j.status === 'DRAFT' && (
                        <Button size="sm" variant="success" className="me-2"
                          onClick={() => publish(j.id)}>Publish</Button>
                      )}
                      {j.status === 'PUBLISHED' && (
                        <Button size="sm" variant="outline-danger"
                          onClick={() => close(j.id)}>Close</Button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Card.Body>
      </Card>
    </>
  );
}
