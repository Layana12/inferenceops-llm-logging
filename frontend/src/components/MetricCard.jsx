export default function MetricCard({ icon: Icon, label, value, tone = "default" }) {
  return (
    <div className={`metric-card ${tone}`}>
      <Icon size={21} />
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}
