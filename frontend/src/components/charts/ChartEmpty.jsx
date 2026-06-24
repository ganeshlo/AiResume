export default function ChartEmpty({ text = 'No data yet' }) {
  return (
    <div className="d-flex flex-column align-items-center justify-content-center h-100 text-muted">
      <i className="bi bi-bar-chart-line fs-3 mb-1 opacity-50" />
      <span className="small">{text}</span>
    </div>
  );
}
