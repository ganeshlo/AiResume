import { useState } from 'react';
import { Alert, Button, Card, Col, Form, Row, Spinner } from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';
import { toast } from 'react-toastify';

import { jobsApi } from '@api/jobs.api';

const EMPTY = {
  title:           '',
  description:     '',
  responsibilities:'',
  requirements:    '',
  location:        '',
  employment_type: 'FULL_TIME',
  experience_min:  0,
  experience_max:  5,
};

export default function PostJobPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState(EMPTY);
  const [saving, setSaving] = useState(false);
  const [aiBusy, setAiBusy] = useState(false);
  const [error, setError]   = useState(null);

  const update = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const aiAssist = async () => {
    if (!form.title) {
      toast.info('Enter at least a job title first.');
      return;
    }
    setAiBusy(true);
    try {
      const { data } = await jobsApi.aiGenerate({
        title: form.title,
        seniority: form.experience_min >= 5 ? 'Senior' : 'Mid',
        location: form.location || 'Remote',
        employment_type: form.employment_type,
      });
      // JD service returns:
      //   { summary, responsibilities:[...], requirements:{must_have, nice_to_have} }
      const reqs = data.requirements || {};
      const toBullets = (arr) => (Array.isArray(arr) ? arr.map((s) => `\u2022 ${s}`).join('\n') : '');
      const reqText = [
        reqs.must_have?.length    ? `Must have:\n${toBullets(reqs.must_have)}`     : null,
        reqs.nice_to_have?.length ? `Nice to have:\n${toBullets(reqs.nice_to_have)}`: null,
      ].filter(Boolean).join('\n\n');
      setForm((f) => ({
        ...f,
        description:      data.summary          ?? data.description ?? f.description,
        responsibilities: Array.isArray(data.responsibilities)
          ? toBullets(data.responsibilities)
          : (data.responsibilities ?? f.responsibilities),
        requirements:     reqText || f.requirements,
      }));
      toast.success('AI suggestions inserted \u2014 review before publishing.');
    } catch (err) {
      toast.error(err.response?.data?.error?.message || err.response?.data?.detail || 'AI assist failed.');
    } finally {
      setAiBusy(false);
    }
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      const { data } = await jobsApi.create(form);
      toast.success('Job created as DRAFT');
      navigate(`/recruiter/jobs`);
    } catch (err) {
      setError(err.response?.data?.error?.message || 'Save failed.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <>
      <h2 className="mb-4">Post a new job</h2>
      {error && <Alert variant="danger">{error}</Alert>}
      <Card className="shadow-sm">
        <Card.Body>
          <Form onSubmit={onSubmit}>
            <Row>
              <Col md={8}>
                <Form.Group className="mb-3">
                  <Form.Label>Title</Form.Label>
                  <Form.Control required value={form.title} onChange={update('title')} />
                </Form.Group>
              </Col>
              <Col md={4}>
                <Form.Group className="mb-3">
                  <Form.Label>Location</Form.Label>
                  <Form.Control value={form.location} onChange={update('location')} placeholder="Remote / City"/>
                </Form.Group>
              </Col>
            </Row>

            <div className="d-flex justify-content-end mb-2">
              <Button variant="outline-primary" size="sm" type="button"
                disabled={aiBusy} onClick={aiAssist}>
                {aiBusy ? <><Spinner size="sm" /> Generating…</> : '✨ AI assist'}
              </Button>
            </div>

            <Form.Group className="mb-3">
              <Form.Label>Description</Form.Label>
              <Form.Control as="textarea" rows={4} required
                value={form.description} onChange={update('description')} />
            </Form.Group>
            <Form.Group className="mb-3">
              <Form.Label>Responsibilities</Form.Label>
              <Form.Control as="textarea" rows={3}
                value={form.responsibilities} onChange={update('responsibilities')} />
            </Form.Group>
            <Form.Group className="mb-3">
              <Form.Label>Requirements</Form.Label>
              <Form.Control as="textarea" rows={3}
                value={form.requirements} onChange={update('requirements')} />
            </Form.Group>

            <Row>
              <Col md={4}>
                <Form.Group className="mb-3">
                  <Form.Label>Employment type</Form.Label>
                  <Form.Select value={form.employment_type} onChange={update('employment_type')}>
                    <option value="FULL_TIME">Full-time</option>
                    <option value="PART_TIME">Part-time</option>
                    <option value="CONTRACT">Contract</option>
                    <option value="INTERNSHIP">Internship</option>
                  </Form.Select>
                </Form.Group>
              </Col>
              <Col md={4}>
                <Form.Group className="mb-3">
                  <Form.Label>Min experience (years)</Form.Label>
                  <Form.Control type="number" min={0}
                    value={form.experience_min}
                    onChange={(e) => setForm({ ...form, experience_min: Number(e.target.value) })} />
                </Form.Group>
              </Col>
              <Col md={4}>
                <Form.Group className="mb-3">
                  <Form.Label>Max experience (years)</Form.Label>
                  <Form.Control type="number" min={0}
                    value={form.experience_max}
                    onChange={(e) => setForm({ ...form, experience_max: Number(e.target.value) })} />
                </Form.Group>
              </Col>
            </Row>

            <Button type="submit" disabled={saving}>
              {saving ? 'Saving…' : 'Save as draft'}
            </Button>
          </Form>
        </Card.Body>
      </Card>
    </>
  );
}
