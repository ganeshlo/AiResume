import { useState } from 'react';
import { Alert, Button, Card, Col, Form, Row } from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';
import { toast } from 'react-toastify';

import { recruitersApi } from '@api/recruiters.api';
import { useAuth } from '@/context/AuthContext.jsx';

const EMPTY = {
  first_name:           '',
  last_name:            '',
  designation:          '',
  phone:                '',
  company_name:         '',
  company_website:      '',
  company_industry:     '',
  company_size:         '',
  company_headquarters: '',
  company_description:  '',
};

/** First-time recruiter wizard.  Posts to /recruiters/onboarding/ which
 *  creates a Company + RecruiterProfile in one shot, then refreshes the
 *  /auth/me/ payload so the route guard knows the user is onboarded. */
export default function OnboardingPage() {
  const { user, refreshUser } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    ...EMPTY,
    first_name: user?.first_name || '',
    last_name:  user?.last_name  || '',
  });
  const [error, setError]     = useState(null);
  const [saving, setSaving]   = useState(false);

  const update = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const onSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      await recruitersApi.onboard(form);
      await refreshUser();
      toast.success('You are all set — welcome!');
      navigate('/recruiter/dashboard', { replace: true });
    } catch (err) {
      const apiErr = err?.response?.data?.error;
      if (apiErr?.details) {
        if (Array.isArray(apiErr.details)) {
          setError(apiErr.details.map((d) => `${d.field}: ${d.message}`).join(' · '));
        } else {
          setError(Object.entries(apiErr.details)
            .map(([k, v]) => `${k}: ${[].concat(v).join(' ')}`).join(' · '));
        }
      } else {
        setError(apiErr?.message || err.message || 'Could not complete onboarding.');
      }
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="container py-5">
      <Card className="mx-auto shadow-sm" style={{ maxWidth: 760 }}>
        <Card.Body className="p-4">
          <h2 className="mb-1">Tell us about your company</h2>
          <p className="text-muted">
            A few quick details so candidates know who they are applying to.
          </p>
          {error && <Alert variant="danger">{error}</Alert>}
          <Form onSubmit={onSubmit}>
            <h5 className="text-uppercase text-muted mt-3 mb-2 small">Your profile</h5>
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
            <Row>
              <Col md={8}>
                <Form.Group className="mb-3">
                  <Form.Label>Designation</Form.Label>
                  <Form.Control placeholder="Talent Acquisition Lead"
                    value={form.designation} onChange={update('designation')} />
                </Form.Group>
              </Col>
              <Col md={4}>
                <Form.Group className="mb-3">
                  <Form.Label>Phone</Form.Label>
                  <Form.Control value={form.phone} onChange={update('phone')} />
                </Form.Group>
              </Col>
            </Row>

            <h5 className="text-uppercase text-muted mt-3 mb-2 small">Company</h5>
            <Form.Group className="mb-3">
              <Form.Label>Company name *</Form.Label>
              <Form.Control required value={form.company_name} onChange={update('company_name')} />
            </Form.Group>
            <Row>
              <Col md={6}>
                <Form.Group className="mb-3">
                  <Form.Label>Website</Form.Label>
                  <Form.Control type="url" placeholder="https://"
                    value={form.company_website} onChange={update('company_website')} />
                </Form.Group>
              </Col>
              <Col md={6}>
                <Form.Group className="mb-3">
                  <Form.Label>Industry</Form.Label>
                  <Form.Control value={form.company_industry} onChange={update('company_industry')} />
                </Form.Group>
              </Col>
            </Row>
            <Row>
              <Col md={4}>
                <Form.Group className="mb-3">
                  <Form.Label>Size</Form.Label>
                  <Form.Select value={form.company_size} onChange={update('company_size')}>
                    <option value="">Select…</option>
                    <option value="1-10">1–10</option>
                    <option value="11-50">11–50</option>
                    <option value="51-200">51–200</option>
                    <option value="201-500">201–500</option>
                    <option value="501-1000">501–1000</option>
                    <option value="1000+">1000+</option>
                  </Form.Select>
                </Form.Group>
              </Col>
              <Col md={8}>
                <Form.Group className="mb-3">
                  <Form.Label>Headquarters</Form.Label>
                  <Form.Control placeholder="City, Country"
                    value={form.company_headquarters} onChange={update('company_headquarters')} />
                </Form.Group>
              </Col>
            </Row>
            <Form.Group className="mb-4">
              <Form.Label>About the company</Form.Label>
              <Form.Control as="textarea" rows={3}
                value={form.company_description} onChange={update('company_description')} />
            </Form.Group>

            <Button type="submit" disabled={saving} className="w-100">
              {saving ? 'Setting things up…' : 'Finish onboarding'}
            </Button>
          </Form>
        </Card.Body>
      </Card>
    </div>
  );
}
