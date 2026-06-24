import { Link } from 'react-router-dom';
import { Card } from 'react-bootstrap';

export default function NotFoundPage() {
  return (
    <div className="d-flex align-items-center justify-content-center min-vh-100 bg-light">
      <Card className="text-center p-5 border-0 shadow-sm">
        <h1 className="display-1 text-primary">404</h1>
        <p className="lead">Sorry, we couldn&apos;t find that page.</p>
        <Link to="/">Take me home</Link>
      </Card>
    </div>
  );
}
