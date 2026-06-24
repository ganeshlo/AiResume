import { Card } from 'react-bootstrap';

/**
 * Card wrapper that gives a chart a title and a fixed-height plotting area
 * (recharts' ResponsiveContainer needs a sized parent).
 */
export default function ChartCard({ title, subtitle, action, children, height = 260, bodyClassName = '' }) {
  return (
    <Card className="shadow-sm h-100">
      <Card.Body className={bodyClassName}>
        <div className="d-flex justify-content-between align-items-start mb-2">
          <div>
            <div className="fw-semibold">{title}</div>
            {subtitle && <div className="text-muted small">{subtitle}</div>}
          </div>
          {action}
        </div>
        <div style={{ width: '100%', height }}>{children}</div>
      </Card.Body>
    </Card>
  );
}
