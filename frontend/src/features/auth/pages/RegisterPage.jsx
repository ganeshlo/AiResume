import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Alert, Button, Card, Form, Row, Col } from 'react-bootstrap';
import { toast } from 'react-toastify';

import { authApi } from '@api/auth.api';
import { useAuth } from '@/context/AuthContext.jsx';
import { ROLES } from '@utils/constants';

export default function RegisterPage() {
  const navigate = useNavigate();
  const { loginWithTokens } = useAuth();
  const [form, setForm] = useState({
    email: '',
    password: '',
    confirm_password: '',
    first_name: '',
    last_name: '',
    role: ROLES.STUDENT,
  });
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  const update = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  /** Format the DRF error envelope (see core.exceptions) into a human string. */
  const formatApiError = (err) => {
    const fallback = 'Registration failed.';
    const apiErr   = err?.response?.data?.error;
    if (!apiErr) return err?.message || fallback;
    const { message, details } = apiErr;
    if (Array.isArray(details) && details.length) {
      return details
        .map((d) => `${d.field && d.field !== '_' ? `${d.field}: ` : ''}${d.message || d}`)
        .join(' · ');
    }
    if (details && typeof details === 'object') {
      return Object.entries(details)
        .map(([k, v]) => `${k}: ${[].concat(v).join(' ')}`)
        .join(' · ');
    }
    return message || fallback;
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    setError(null);

    if (form.password.length < 12) {
      setError('Password must be at least 12 characters long.');
      return;
    }
    if (form.password !== form.confirm_password) {
      setError('Passwords do not match.');
      return;
    }

    setLoading(true);
    try {
      const { data } = await authApi.register(form);
      // Backend returns { user, access, refresh } → sign the user in immediately.
      if (data?.access && data?.refresh) {
        loginWithTokens(data);
        toast.success('Welcome! Your account is ready.');
        let redirect = '/student/dashboard';
        if (data.user?.role === ROLES.RECRUITER) {
          // Fresh recruiters never have a profile yet → straight to onboarding.
          redirect = data.user?.onboarded ? '/recruiter/dashboard' : '/recruiter/onboarding';
        }
        navigate(redirect, { replace: true });
      } else {
        // Fallback path if the API ever changes back to user-only.
        toast.success('Account created. Please sign in.');
        navigate('/login', { replace: true });
      }
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card className="mx-auto shadow-sm" style={{ maxWidth: 560 }}>
      <Card.Body className="p-4">
        <h3 className="text-center mb-4">Create your account</h3>
        {error && <Alert variant="danger">{error}</Alert>}
        <Form onSubmit={onSubmit}>
          <Row>
            <Col md={6}>
              <Form.Group className="mb-3">
                <Form.Label>First name</Form.Label>
                <Form.Control required value={form.first_name} onChange={update('first_name')} />
              </Form.Group>
            </Col>
            <Col md={6}>
              <Form.Group className="mb-3">
                <Form.Label>Last name</Form.Label>
                <Form.Control required value={form.last_name} onChange={update('last_name')} />
              </Form.Group>
            </Col>
          </Row>
          <Form.Group className="mb-3">
            <Form.Label>Email</Form.Label>
            <Form.Control type="email" required autoComplete="email"
              value={form.email} onChange={update('email')} />
          </Form.Group>
          <Form.Group className="mb-3">
            <Form.Label>I am a…</Form.Label>
            <Form.Select value={form.role} onChange={update('role')}>
              <option value={ROLES.STUDENT}>Student / Job seeker</option>
              <option value={ROLES.RECRUITER}>Recruiter / Hiring manager</option>
            </Form.Select>
          </Form.Group>
          <Row>
            <Col md={6}>
              <Form.Group className="mb-3">
                <Form.Label>Password</Form.Label>
                <Form.Control type="password" required minLength={12}
                  autoComplete="new-password"
                  value={form.password} onChange={update('password')} />
                <Form.Text className="text-muted">At least 12 characters.</Form.Text>
              </Form.Group>
            </Col>
            <Col md={6}>
              <Form.Group className="mb-3">
                <Form.Label>Confirm</Form.Label>
                <Form.Control type="password" required minLength={12}
                  autoComplete="new-password"
                  value={form.confirm_password} onChange={update('confirm_password')} />
              </Form.Group>
            </Col>
          </Row>
          <Button type="submit" disabled={loading} className="w-100">
            {loading ? 'Creating…' : 'Create account'}
          </Button>
        </Form>
        <p className="text-center text-muted mt-3 mb-0">
          Already have an account? <Link to="/login">Sign in</Link>
        </p>
      </Card.Body>
    </Card>
  );
}
