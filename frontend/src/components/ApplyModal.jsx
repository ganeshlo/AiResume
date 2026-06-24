import { useState } from 'react';
import { Button, Form, Modal, Spinner } from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';
import { toast } from 'react-toastify';

import { aiApi } from '@api/ai.api';
import { applicationsApi } from '@api/applications.api';

const TONES = [
  { value: 'professional',   label: 'Professional' },
  { value: 'enthusiastic',   label: 'Enthusiastic' },
  { value: 'formal',         label: 'Formal' },
  { value: 'conversational', label: 'Conversational' },
];

/**
 * Apply-to-job modal with an optional AI-drafted cover letter.
 *
 * Props:
 *   show      – boolean
 *   onHide    – () => void
 *   job       – { id, title, company }
 *   onApplied – () => void   (called after a successful submit)
 */
export default function ApplyModal({ show, onHide, job, onApplied }) {
  const navigate = useNavigate();
  const [coverLetter, setCoverLetter] = useState('');
  const [tone, setTone]               = useState('professional');
  const [generating, setGenerating]   = useState(false);
  const [submitting, setSubmitting]   = useState(false);

  const reset = () => {
    setCoverLetter('');
    setTone('professional');
    setGenerating(false);
    setSubmitting(false);
  };

  const close = () => { if (!submitting && !generating) { reset(); onHide(); } };

  const generate = async () => {
    setGenerating(true);
    try {
      const { data } = await aiApi.coverLetter({ job_id: job.id, tone });
      setCoverLetter(data.cover_letter || '');
      toast.success(data._fake ? 'Draft ready (AI offline sample)' : 'Cover letter drafted');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Could not generate a cover letter.');
    } finally {
      setGenerating(false);
    }
  };

  const submit = async () => {
    setSubmitting(true);
    try {
      await applicationsApi.create({ job_id: job.id, cover_letter: coverLetter.trim() });
      toast.success('Application submitted!');
      reset();
      onApplied?.();
      onHide();
    } catch (err) {
      const apiErr = err.response?.data?.error;
      const details = apiErr?.details;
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
      setSubmitting(false);
    }
  };

  return (
    <Modal show={show} onHide={close} centered size="lg">
      <Modal.Header closeButton>
        <Modal.Title className="h5">
          Apply to {job?.title}
          {job?.company?.name && <span className="text-muted"> · {job.company.name}</span>}
        </Modal.Title>
      </Modal.Header>
      <Modal.Body>
        <div className="d-flex justify-content-between align-items-end gap-2 mb-2 flex-wrap">
          <Form.Label className="mb-0 fw-semibold">Cover letter <span className="text-muted fw-normal">(optional)</span></Form.Label>
          <div className="d-flex align-items-end gap-2">
            <div>
              <Form.Label className="small text-muted mb-0">Tone</Form.Label>
              <Form.Select
                size="sm" value={tone} style={{ width: 160 }}
                onChange={(e) => setTone(e.target.value)}
                disabled={generating || submitting}
              >
                {TONES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
              </Form.Select>
            </div>
            <Button
              variant="outline-primary" size="sm"
              onClick={generate} disabled={generating || submitting}
            >
              {generating
                ? <><Spinner size="sm" className="me-1" />Drafting…</>
                : <><i className="bi bi-magic me-1" />Generate with AI</>}
            </Button>
          </div>
        </div>

        <Form.Control
          as="textarea" rows={12}
          placeholder="Write a short note to the hiring team, or let AI draft one for you…"
          value={coverLetter}
          onChange={(e) => setCoverLetter(e.target.value)}
          disabled={submitting}
        />
        <Form.Text className="text-muted">
          {coverLetter.length} characters · You can edit the draft before submitting.
        </Form.Text>
      </Modal.Body>
      <Modal.Footer>
        <Button variant="light" onClick={close} disabled={submitting || generating}>
          Cancel
        </Button>
        <Button onClick={submit} disabled={submitting || generating}>
          {submitting
            ? <><Spinner size="sm" className="me-1" />Submitting…</>
            : 'Submit application'}
        </Button>
      </Modal.Footer>
    </Modal>
  );
}
