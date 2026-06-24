import { useState } from 'react';
import { Badge, Button, Card, Form, InputGroup } from 'react-bootstrap';
import { toast } from 'react-toastify';

import { studentsApi } from '@api/students.api';

const PROFICIENCY = ['BEGINNER', 'INTERMEDIATE', 'ADVANCED', 'EXPERT'];
const PROF_COLOR = {
  BEGINNER: 'secondary', INTERMEDIATE: 'info', ADVANCED: 'primary', EXPERT: 'success',
};

export default function SkillsSection({ skills = [], onChanged }) {
  const [name, setName] = useState('');
  const [proficiency, setProficiency] = useState('INTERMEDIATE');
  const [busy, setBusy] = useState(false);

  const add = async (e) => {
    e.preventDefault();
    const trimmed = name.trim();
    if (!trimmed) return;
    setBusy(true);
    try {
      await studentsApi.skills.create({ name: trimmed, proficiency });
      setName('');
      setProficiency('INTERMEDIATE');
      onChanged?.();
    } catch (err) {
      toast.error(err.response?.data?.name?.[0] || 'Could not add skill.');
    } finally {
      setBusy(false);
    }
  };

  const remove = async (id) => {
    try {
      await studentsApi.skills.remove(id);
      onChanged?.();
    } catch {
      toast.error('Could not remove skill.');
    }
  };

  return (
    <Card className="shadow-sm mb-4">
      <Card.Header className="bg-white fw-semibold">
        <i className="bi bi-stars me-2" />Skills
      </Card.Header>
      <Card.Body>
        <Form onSubmit={add} className="mb-3">
          <InputGroup>
            <Form.Control
              placeholder="Add a skill (e.g. React, Python, SQL)…"
              value={name} onChange={(e) => setName(e.target.value)}
            />
            <Form.Select
              style={{ maxWidth: 160 }} value={proficiency}
              onChange={(e) => setProficiency(e.target.value)}
            >
              {PROFICIENCY.map((p) => (
                <option key={p} value={p}>{p[0] + p.slice(1).toLowerCase()}</option>
              ))}
            </Form.Select>
            <Button type="submit" disabled={busy || !name.trim()}>
              <i className="bi bi-plus-lg" />
            </Button>
          </InputGroup>
        </Form>

        {skills.length === 0 ? (
          <div className="text-muted small text-center py-2">
            No skills yet — add a few to boost your match scores.
          </div>
        ) : (
          <div className="d-flex flex-wrap gap-2">
            {skills.map((s) => (
              <Badge
                key={s.id}
                bg={PROF_COLOR[s.proficiency] || 'secondary'}
                className="d-inline-flex align-items-center gap-2 py-2 px-3"
                style={{ fontSize: '.85rem' }}
              >
                {s.skill?.name}
                <span className="opacity-75 small">· {s.proficiency?.toLowerCase()}</span>
                <i
                  className="bi bi-x-circle"
                  role="button"
                  title="Remove"
                  onClick={() => remove(s.id)}
                  style={{ cursor: 'pointer' }}
                />
              </Badge>
            ))}
          </div>
        )}
      </Card.Body>
    </Card>
  );
}
