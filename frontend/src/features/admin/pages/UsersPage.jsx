import { useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, Form, Spinner, Table } from 'react-bootstrap';
import { toast } from 'react-toastify';

import { adminApi } from '@api/admin.api';

const ROLE_VARIANT = {
  STUDENT:   'primary',
  RECRUITER: 'success',
  ADMIN:     'danger',
};

export default function UsersPage() {
  const [users, setUsers]     = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch]   = useState('');

  const refresh = (q = '') => {
    setLoading(true);
    adminApi.users.list({ search: q || undefined })
      .then((res) => setUsers(res.data.results || res.data))
      .finally(() => setLoading(false));
  };

  useEffect(() => { refresh(); }, []);

  const toggleActive = async (u) => {
    try {
      await adminApi.users.update(u.id, { is_active: !u.is_active });
      toast.success(`User ${u.is_active ? 'deactivated' : 'activated'}`);
      refresh(search);
    } catch (err) {
      toast.error(err.response?.data?.error?.message || 'Update failed.');
    }
  };

  return (
    <>
      <h2 className="mb-4">Users</h2>
      <Form className="mb-3" onSubmit={(e) => { e.preventDefault(); refresh(search); }}>
        <Form.Control placeholder="Search by email or name…"
          value={search} onChange={(e) => setSearch(e.target.value)} />
      </Form>

      <Card className="shadow-sm">
        <Card.Body className="p-0">
          {loading ? <div className="text-center p-4"><Spinner /></div>
            : users.length === 0 ? (
              <Alert variant="light" className="m-3 mb-0">No users found.</Alert>
            ) : (
              <Table responsive hover className="mb-0">
                <thead>
                  <tr>
                    <th>Email</th>
                    <th>Name</th>
                    <th>Role</th>
                    <th>Active</th>
                    <th>Joined</th>
                    <th className="text-end">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td>{u.email}</td>
                      <td>{[u.first_name, u.last_name].filter(Boolean).join(' ') || '—'}</td>
                      <td><Badge bg={ROLE_VARIANT[u.role] || 'secondary'}>{u.role}</Badge></td>
                      <td>{u.is_active ? '✓' : '✕'}</td>
                      <td>{new Date(u.date_joined).toLocaleDateString()}</td>
                      <td className="text-end">
                        <Button size="sm" variant={u.is_active ? 'outline-danger' : 'outline-success'}
                          onClick={() => toggleActive(u)}>
                          {u.is_active ? 'Deactivate' : 'Activate'}
                        </Button>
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
