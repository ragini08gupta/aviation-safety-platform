import { useState } from "react";
import { mapData } from "../../data/mapData";
import "../../styles/search.css";
import { Link } from "react-router-dom";
export default function Search() {
  const [searchTerm, setSearchTerm] = useState("");

  const filteredAccidents = mapData.filter((accident) =>
    accident.location.toLowerCase().includes(searchTerm.toLowerCase()) ||
    accident.aircraft_type.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="search-page">
      <h1>Search Accidents</h1>

      <input
        type="text"
        placeholder="Search by location or aircraft..."
        value={searchTerm}
        onChange={(e) => setSearchTerm(e.target.value)}
        className="search-input"
      />

      <table className="accidents-table">
        <thead>
          <tr>
            <th>Date</th>
            <th>Location</th>
            <th>Aircraft</th>
            <th>Severity</th>
            <th>Fatalities</th>
          </tr>
        </thead>

        <tbody>
          {filteredAccidents.map((accident) => (
            <tr key={accident.id}>
              <td>{accident.date}</td>
              <td>
  <Link to={`/accidents/${accident.id}`}>
    {accident.location}
  </Link>
</td>
              <td>{accident.aircraft_type}</td>
              <td>{accident.severity}</td>
              <td>{accident.fatalities}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}