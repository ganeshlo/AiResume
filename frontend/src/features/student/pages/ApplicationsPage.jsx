import { useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, Spinner, Table } from 'react-bootstrap';
import { Link } from 'react-router-dom';
import { toast } from 'react-toastify';

import { applicationsApi } from '@api/applications.api';
import { STATUS_BADGE, WITHDRAWABLE } from '@utils/constants';

export default function ApplicationsPage() {
  const [items, setItems]     = useState([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId]   = useState(null);

  const load = () => {
    setLoading(true);
    applicationsApi.list()
      .then((res) => setItems(res.data.results || res.data))
      .catch((e) => toast.error(e?.response?.data?.detail || 'Failed to load applications'))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const withdraw = async (a) => {
    if (!window.confirm(`Withdraw application to "${a.job?.title}"?`)) return;
    setBusyId(a.id);
    try {
      const { data } = await applicationsApi.withdraw(a.id);
      setItems((prev) => prev.map((x) => (x.id === a.id ? { ...x, ...data } : x)));
      toast.success('Application withdrawn.');
    } catch (e) {
      toast.error(e?.response?.data?.detail || 'Withdraw failed.');
    } finally {
      setBusyId(null);
    }
  };

  if (loading) return <div className="text-center p-5"><Spinner /></div>;

  return (
    <>
      <h2 className="mb-4">My applications</h2>
      <Card className="shadow-sm">
        <Card.Body className="p-0">
          {items.length === 0 ? (
            <Alert variant="light" className="m-3 mb-0">
              You haven't applied to any jobs yet. <Link to="/student/jobs">Browse jobs &rarr;</Link>
            </Alert>
          ) : (
            <Table responsive hover className="mb-0 align-middle">
              <thead>
                <tr>
                  <th>Job</th>
                  <th>Company</th>
                  <th>Applied</th>
                  <th>Status</th>
                  <th>Match</th>
                  <th className="text-end">Actions</th>
                </tr>
              </thead>
              <tbody>
                {items.map((a) => (
                  <tr key={a.id}>
                    <td>
                      {a.job?.id ? (
                        <Link to={`/student/jobs/${a.job.id}`} className="text-decoration-none">
                          {a.job?.title || '—'}
                        </Link>
                      ) : (a.job?.title || '—')}
                    </td>
                    <td>{a.job?.company?.name || '—'}</td>
                    <td className="text-muted small">
                      {new Date(a.created_at).toLocaleDateString()}
                    </td>
                    <td>
                      <Badge bg={STATUS_BADGE[a.status] || 'secondary'}>{a.status}</Badge>
                    </td>
                    <td>{a.match_score != null ? `${Math.round(a.match_score * 100)}%` : '—'}</td>
                    <td className="text-end">
                      {WITHDRAWABLE.has(a.status) && (
                        <Button
                          variant="outline-danger"
                          size="sm"
                          onClick={() => withdraw(a)}
                          disabled={busyId === a.id}
                        >
                          {busyId === a.id
                            ? <Spinner size="sm" animation="border" />
                            : <><i className="bi bi-x-circle me-1" />Withdraw</>}
                        </Button>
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
