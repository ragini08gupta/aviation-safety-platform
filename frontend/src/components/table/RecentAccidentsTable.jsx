import { dashboardData } from "../../data/dashboardData";
import "./RecentAccidentsTable.css";

export default function RecentAccidentsTable() {
  return (
    <table className="accidents-table">
      <thead>
        <tr>
          <th>Date</th>
          <th>Location</th>
          <th>Aircraft</th>
          <th>Severity</th>
        </tr>
      </thead>

      <tbody>
        {dashboardData.recentAccidents.map((accident) => (
          <tr key={accident.id}>
            <td>{accident.date}</td>
            <td>{accident.location}</td>
            <td>{accident.aircraft}</td>
            <td>{accident.severity}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}