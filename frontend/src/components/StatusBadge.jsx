export default function StatusBadge({ status }) {
  const map = {
    LOW: { cls: 'badge-low', label: 'LOW 🟢' },
    MEDIUM: { cls: 'badge-medium', label: 'MEDIUM 🟡' },
    HIGH: { cls: 'badge-high', label: 'HIGH 🔴' },
  }
  const conf = map[status] || map.LOW
  return <span className={`badge ${conf.cls}`}>{conf.label}</span>
}
