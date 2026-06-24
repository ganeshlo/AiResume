import { Link } from 'react-router-dom';
import { Card } from 'react-bootstrap';

export default function ForbiddenPage() {
  return (
    <Card className="text-center p-5 border-0 shadow-sm">
      <i className="bi bi-lock-fill text-danger" style={{ fontSize: '5rem' }} />
      <h2>403 — Forbidden</h2>
      <p className="text-muted">You don&apos;t have access to this resource.</p>
      <Link to="/">Go home</Link>
    </Card>
  );
}
