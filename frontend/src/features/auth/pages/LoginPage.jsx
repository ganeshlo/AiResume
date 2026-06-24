import { useState } from 'react';
import { useNavigate, Link, useLocation } from 'react-router-dom';
import { Alert, Button, Card, Form } from 'react-bootstrap';
import { toast } from 'react-toastify';

import { useAuth } from '@/context/AuthContext.jsx';
import { ROLES } from '@utils/constants';

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ email: '', password: '' });
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  const onSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const user = await login(form.email, form.password);
      toast.success('Welcome back!');
      const redirectMap = {
        [ROLES.STUDENT]:   '/student/dashboard',
        [ROLES.RECRUITER]: user?.onboarded === false ? '/recruiter/onboarding' : '/recruiter/dashboard',
        [ROLES.ADMIN]:     '/admin/dashboard',
      };
      navigate(location.state?.from?.pathname || redirectMap[user.role] || '/');
    } catch (err) {
      setError(err.response?.data?.error?.message || 'Invalid credentials.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card className="mx-auto shadow-sm" style={{ maxWidth: 420 }}>
      <Card.Body className="p-4">
        <h3 className="text-center mb-4">Sign in</h3>
        {error && <Alert variant="danger">{error}</Alert>}
        <Form onSubmit={onSubmit}>
          <Form.Group className="mb-3">
            <Form.Label>Email</Form.Label>
            <Form.Control
              type="email" autoComplete="email" required
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
            />
          </Form.Group>
          <Form.Group className="mb-3">
            <Form.Label>Password</Form.Label>
            <Form.Control
              type="password" autoComplete="current-password" required
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
            />
          </Form.Group>
          <Button type="submit" disabled={loading} className="w-100">
            {loading ? 'Signing in…' : 'Sign in'}
          </Button>
        </Form>
        <p className="text-center text-muted mt-3 mb-0">
          New here? <Link to="/register">Create an account</Link>
        </p>
      </Card.Body>
    </Card>
  );
}
