import "./Card.css";

export default function Card({ title, value, change }) {
  return (
    <div className="card">
      <h3>{title}</h3>

      <h1>{value}</h1>

      <p className="change">{change}</p>
    </div>
  );
}