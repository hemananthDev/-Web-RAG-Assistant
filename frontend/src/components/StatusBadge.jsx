export default function StatusBadge({ status }) {
  const variants = {
    active: 'success',
    indexing: 'warning',
    error: 'error',
    healthy: 'success',
    degraded: 'warning',
  };

  return (
    <span className={`badge badge-${variants[status] || 'warning'}`}>
      {status}
    </span>
  );
}
