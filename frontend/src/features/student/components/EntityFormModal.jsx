import { useEffect, useState } from 'react';
import { Button, Col, Form, Modal, Row, Spinner } from 'react-bootstrap';

/**
 * Generic, schema-driven form modal used by the profile CRUD sections.
 *
 * fields: [{ name, label, type, required, options, col, placeholder, help }]
 *   type ∈ text | textarea | number | date | url | select | checkbox | tags
 *   (tags = comma-separated string ⇄ array)
 */
export default function EntityFormModal({
  show, title, fields, initial, onSubmit, onHide, saving,
}) {
  const [values, setValues] = useState({});

  useEffect(() => {
    if (!show) return;
    const seed = {};
    fields.forEach((f) => {
      const v = initial?.[f.name];
      seed[f.name] = f.type === 'tags'
        ? (Array.isArray(v) ? v.join(', ') : (v || ''))
        : f.type === 'checkbox'
          ? !!v
          : (v ?? '');
    });
    setValues(seed);
  }, [show, initial, fields]);

  const set = (name, value) => setValues((p) => ({ ...p, [name]: value }));

  const submit = (e) => {
    e.preventDefault();
    const payload = {};
    fields.forEach((f) => {
      let v = values[f.name];
      if (f.type === 'tags') {
        v = String(v || '').split(',').map((s) => s.trim()).filter(Boolean);
      } else if (f.type === 'number') {
        v = v === '' || v == null ? null : Number(v);
      } else if (f.type === 'date') {
        v = v || null;
      }
      payload[f.name] = v;
    });
    onSubmit(payload);
  };

  return (
    <Modal show={show} onHide={onHide} centered size="lg">
      <Modal.Header closeButton><Modal.Title className="h5">{title}</Modal.Title></Modal.Header>
      <Form onSubmit={submit}>
        <Modal.Body>
          <Row className="g-3">
            {fields.map((f) => (
              <Col xs={12} md={f.col || 12} key={f.name}>
                {f.type === 'checkbox' ? (
                  <Form.Check
                    type="switch" id={`fld-${f.name}`} label={f.label}
                    checked={!!values[f.name]}
                    onChange={(e) => set(f.name, e.target.checked)}
                  />
                ) : (
                  <Form.Group>
                    <Form.Label className="small fw-semibold mb-1">
                      {f.label}{f.required && <span className="text-danger"> *</span>}
                    </Form.Label>
                    {f.type === 'textarea' ? (
                      <Form.Control
                        as="textarea" rows={f.rows || 3}
                        value={values[f.name] || ''} required={f.required}
                        placeholder={f.placeholder}
                        onChange={(e) => set(f.name, e.target.value)}
                      />
                    ) : f.type === 'select' ? (
                      <Form.Select
                        value={values[f.name] || ''} required={f.required}
                        onChange={(e) => set(f.name, e.target.value)}
                      >
                        {(f.options || []).map((o) => (
                          <option key={o.value} value={o.value}>{o.label}</option>
                        ))}
                      </Form.Select>
                    ) : (
                      <Form.Control
                        type={f.type === 'tags' ? 'text' : f.type}
                        value={values[f.name] ?? ''} required={f.required}
                        placeholder={f.placeholder}
                        min={f.type === 'number' ? 0 : undefined}
                        step={f.type === 'number' ? (f.step || 1) : undefined}
                        onChange={(e) => set(f.name, e.target.value)}
                      />
                    )}
                    {f.help && <Form.Text className="text-muted">{f.help}</Form.Text>}
                  </Form.Group>
                )}
              </Col>
            ))}
          </Row>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="light" onClick={onHide} disabled={saving}>Cancel</Button>
          <Button type="submit" disabled={saving}>
            {saving ? <><Spinner size="sm" className="me-1" />Saving…</> : 'Save'}
          </Button>
        </Modal.Footer>
      </Form>
    </Modal>
  );
}
