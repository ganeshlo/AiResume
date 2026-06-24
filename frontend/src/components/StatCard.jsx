import { Card } from 'react-bootstrap';
import { Link } from 'react-router-dom';

/**
 * Compact KPI card with an optional icon chip and link target.
 * `accent` must be a 6-digit hex (a 10%-alpha tint is derived for the chip).
 */
export default function StatCard({ label, value, to, icon, accent = '#4f46e5' }) {
  const body = (
    <Card.Body className="d-flex align-items-center gap-3">
      {icon && (
        <div
          className="d-flex align-items-center justify-content-center rounded-3 flex-shrink-0"
          style={{ width: 46, height: 46, background: `${accent}1a`, color: accent }}
        >
          <i className={`bi bi-${icon} fs-5`} />
        </div>
      )}
      <div className="min-width-0">
        <div className="text-muted small text-uppercase" style={{ letterSpacing: '.03em' }}>{label}</div>
        <div className="h3 fw-bold mb-0">{value}</div>
      </div>
    </Card.Body>
  );

  if (to) {
    return (
      <Card as={Link} to={to} className="text-decoration-none text-dark shadow-sm h-100 stat-card">
        {body}
      </Card>
    );
  }
  return <Card className="shadow-sm h-100 stat-card">{body}</Card>;
}
