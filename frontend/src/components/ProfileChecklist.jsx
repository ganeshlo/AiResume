import { Card, ProgressBar } from 'react-bootstrap';
import { Link } from 'react-router-dom';

/** Actionable getting-started checklist driven by the student dashboard payload. */
export default function ProfileChecklist({ data }) {
  const items = [
    { ok: (data?.profile_completion ?? 0) >= 80, label: 'Complete your profile',       to: '/student/profile' },
    { ok: (data?.resumes_count ?? 0) > 0,        label: 'Upload a résumé',              to: '/student/resumes' },
    { ok: (data?.applications_count ?? 0) > 0,   label: 'Apply to your first job',      to: '/student/jobs' },
    { ok: (data?.recommendations_count ?? 0) > 0, label: 'Explore recommended jobs',    to: '/student/recommendations' },
  ];
  const done = items.filter((i) => i.ok).length;
  const pct = Math.round((done / items.length) * 100);

  return (
    <Card className="shadow-sm h-100">
      <Card.Header className="bg-white fw-semibold d-flex justify-content-between align-items-center">
        <span>Getting started</span>
        <span className="text-muted small">{done}/{items.length}</span>
      </Card.Header>
      <Card.Body>
        <ProgressBar now={pct} className="mb-3" style={{ height: 8 }} />
        <ul className="list-unstyled mb-0 d-flex flex-column gap-2">
          {items.map((it) => (
            <li key={it.label} className="d-flex align-items-center gap-2">
              <i className={`bi ${it.ok ? 'bi-check-circle-fill text-success' : 'bi-circle text-muted'}`} />
              {it.ok
                ? <span className="text-muted text-decoration-line-through">{it.label}</span>
                : <Link to={it.to} className="text-decoration-none">{it.label}</Link>}
            </li>
          ))}
        </ul>
      </Card.Body>
    </Card>
  );
}
