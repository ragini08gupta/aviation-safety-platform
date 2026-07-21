import { Link } from "react-router-dom";

export default function TimelineCard({ accident }) {
  return (
    <Link
      to={`/accidents/${accident.id}`}
      className="timeline-link"
    >
      <div className="timeline-card">

        <div className="timeline-date">
          {accident.date}
        </div>

        <h3>{accident.aircraft}</h3>

        <p>
          <strong>Location:</strong> {accident.location}
        </p>

        <p>
          <strong>Severity:</strong> {accident.severity}
        </p>

        <p>
          <strong>Fatalities:</strong> {accident.fatalities}
        </p>

        <span className="timeline-cause">
          {accident.cause}
        </span>

      </div>
    </Link>
  );
}