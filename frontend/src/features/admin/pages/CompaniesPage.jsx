import { useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, Spinner, Table } from 'react-bootstrap';
import { toast } from 'react-toastify';

import { adminApi } from '@api/admin.api';

export default function CompaniesPage() {
  const [companies, setCompanies] = useState([]);
  const [loading, setLoading]     = useState(true);

  const refresh = () => {
    setLoading(true);
    adminApi.companies.list()
      .then((res) => setCompanies(res.data.results || res.data))
      .finally(() => setLoading(false));
  };

  useEffect(() => { refresh(); }, []);

  const verify = async (id) => {
    try {
      await adminApi.companies.verify(id);
      toast.success('Company verified');
      refresh();
    } catch (err) {
      toast.error(err.response?.data?.error?.message || 'Verify failed.');
    }
  };

  if (loading) return <div className="text-center p-5"><Spinner /></div>;

  return (
    <>
      <h2 className="mb-4">Companies</h2>
      <Card className="shadow-sm">
        <Card.Body className="p-0">
          {companies.length === 0 ? (
            <Alert variant="light" className="m-3 mb-0">No companies registered yet.</Alert>
          ) : (
            <Table responsive hover className="mb-0">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Industry</th>
                  <th>Size</th>
                  <th>Verified</th>
                  <th className="text-end">Actions</th>
                </tr>
              </thead>
              <tbody>
                {companies.map((c) => (
                  <tr key={c.id}>
                    <td>{c.name}</td>
                    <td>{c.industry || '—'}</td>
                    <td>{c.size || '—'}</td>
                    <td>
                      {c.is_verified
                        ? <Badge bg="success">Verified</Badge>
                        : <Badge bg="warning" text="dark">Pending</Badge>}
                    </td>
                    <td className="text-end">
                      {!c.is_verified && (
                        <Button size="sm" variant="success" onClick={() => verify(c.id)}>
                          Verify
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
