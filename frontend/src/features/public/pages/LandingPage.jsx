import { Link } from 'react-router-dom';
import { Button, Card, Col, Row } from 'react-bootstrap';

export default function LandingPage() {
  return (
    <>
      <Row className="align-items-center mb-5">
        <Col lg={7}>
          <h1 className="display-4 fw-bold">Hire smarter. Get hired faster.</h1>
          <p className="lead text-muted">
            SmartHire AI matches candidates and jobs using state-of-the-art language models,
            semantic embeddings, and explainable scoring.
          </p>
          <div className="d-flex gap-2 mt-4">
            <Button as={Link} to="/register" variant="primary" size="lg">Get started</Button>
            <Button as={Link} to="/login"    variant="outline-primary" size="lg">Sign in</Button>
          </div>
        </Col>
        <Col lg={5} className="d-none d-lg-block text-center">
          <i className="bi bi-stars text-primary" style={{ fontSize: '12rem' }} />
        </Col>
      </Row>

      <Row className="g-4">
        {[
          { icon: 'lightning-charge', title: 'AI Resume Parsing',    desc: 'spaCy + Gemini extract skills, education, experience in seconds.' },
          { icon: 'graph-up-arrow',   title: 'Semantic Matching',    desc: 'Sentence-Transformer embeddings + pgvector for true relevance.' },
          { icon: 'shield-check',     title: 'Bias-Aware Ranking',   desc: 'Transparent score breakdown for every shortlisted candidate.' },
        ].map((f) => (
          <Col md={4} key={f.title}>
            <Card className="h-100 border-0 shadow-sm">
              <Card.Body>
                <i className={`bi bi-${f.icon} text-primary fs-1`} />
                <Card.Title className="mt-2">{f.title}</Card.Title>
                <Card.Text className="text-muted">{f.desc}</Card.Text>
              </Card.Body>
            </Card>
          </Col>
        ))}
      </Row>
    </>
  );
}
