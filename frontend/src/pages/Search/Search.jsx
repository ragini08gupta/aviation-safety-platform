import { Link } from "react-router-dom";
import useSearch from "../../hooks/useSearch";
import "../../styles/search.css";

export default function Search() {
  const {
    query,
    setQuery,
    severity,
    setSeverity,
    aircraft,
    setAircraft,
    results,
  } = useSearch();

  const loading = false;

  return (
    <div className="search-page">
      <h1>Search Accidents</h1>

      <div className="search-filters">
      <select
  value={severity}
  onChange={(e) => setSeverity(e.target.value)}
>          <option value="">All Severity</option>
<option value="Minor">Minor</option>
<option value="Major">Major</option>
        </select>

        <select
  value={aircraft}
  onChange={(e) => setAircraft(e.target.value)}
>
<option value="">All Aircraft</option>
<option value="Boeing 737">Boeing 737</option>
<option value="Airbus A320">Airbus A320</option>
<option value="ATR 72">ATR 72</option>
        </select>
      </div>

      <input
        type="text"
        placeholder="Search by location or aircraft..."
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        className="search-input"
      />

      {loading && <p>Loading accidents...</p>}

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
          {results.length > 0 ? (
            results.map((accident) => (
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
            ))
          ) : (
            <tr>
              <td colSpan="5" style={{ textAlign: "center", padding: "20px" }}>
                No accidents found.
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}