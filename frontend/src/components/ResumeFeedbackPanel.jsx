import { Badge, ProgressBar } from 'react-bootstrap';

/** Map a 0-100 score to a bootstrap variant. */
function scoreVariant(score) {
  if (score >= 80) return 'success';
  if (score >= 60) return 'info';
  if (score >= 40) return 'warning';
  return 'danger';
}

function ScoreRing({ label, value }) {
  if (value == null) return null;
  const variant = scoreVariant(value);
  return (
    <div className="mb-3">
      <div className="d-flex justify-content-between small mb-1">
        <span className="fw-semibold">{label}</span>
        <span className={`text-${variant}`}>{Math.round(value)}/100</span>
      </div>
      <ProgressBar now={value} variant={variant} style={{ height: 8 }} />
    </div>
  );
}

function ItemList({ title, icon, variant, items }) {
  if (!items || items.length === 0) return null;
  return (
    <div className="mb-3">
      <div className="fw-semibold small mb-1">{title}</div>
      <ul className="list-unstyled mb-0 small">
        {items.map((item, i) => (
          <li key={i} className="d-flex gap-2 mb-1">
            <i className={`bi ${icon} text-${variant} mt-1`} />
            <span>{item}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

/**
 * Renders structured résumé feedback. Tolerant of both the offline
 * fake-mode schema and the richer documented Gemini schema.
 */
export default function ResumeFeedbackPanel({ feedback }) {
  if (!feedback) return null;

  // Plain-string fallback (shouldn't normally happen).
  if (typeof feedback === 'string') {
    return <pre className="small mb-0" style={{ whiteSpace: 'pre-wrap' }}>{feedback}</pre>;
  }

  const overall   = feedback.overall_score ?? feedback.score ?? null;
  const ats       = feedback.ats_compatibility ?? feedback.ats_score ?? null;
  const strengths = feedback.strengths || [];
  const weaknesses = feedback.weaknesses || feedback.improvements || [];
  const keywords  = feedback.missing_keywords || feedback.suggested_keywords || [];
  const suggestions = feedback.suggestions || [];
  const sections  = feedback.section_feedback || null;

  return (
    <div className="mt-3">
      <ScoreRing label="Overall" value={overall} />
      <ScoreRing label="ATS compatibility" value={ats} />

      <ItemList title="Strengths"  icon="bi-check-circle-fill" variant="success" items={strengths} />
      <ItemList title="Improve"    icon="bi-exclamation-circle-fill" variant="warning" items={weaknesses} />

      {keywords.length > 0 && (
        <div className="mb-3">
          <div className="fw-semibold small mb-1">Missing keywords</div>
          <div className="d-flex flex-wrap gap-1">
            {keywords.map((k) => (
              <Badge key={k} bg="light" text="dark" className="border">{k}</Badge>
            ))}
          </div>
        </div>
      )}

      <ItemList title="Suggestions" icon="bi-lightbulb-fill" variant="primary" items={suggestions} />

      {sections && typeof sections === 'object' && (
        <div className="mb-1">
          <div className="fw-semibold small mb-1">Section notes</div>
          {Object.entries(sections).map(([name, note]) => (
            note ? (
              <div key={name} className="small mb-2">
                <span className="text-capitalize fw-semibold">{name}: </span>
                <span className="text-muted">{note}</span>
              </div>
            ) : null
          ))}
        </div>
      )}

      {feedback._fake && (
        <div className="text-muted fst-italic small mt-2">
          <i className="bi bi-info-circle me-1" />
          Sample feedback (AI offline mode).
        </div>
      )}
    </div>
  );
}
