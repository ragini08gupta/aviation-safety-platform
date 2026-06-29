import { useParams } from "react-router-dom";
import { mapData } from "../../data/mapData";
import "../../styles/accidentDetail.css";

export default function AccidentDetail() {
  const { id } = useParams();

  const accident = mapData.find(
    (item) => item.id === Number(id)
  );

  if (!accident) {
    return <h2>Accident not found.</h2>;
  }

  return (
    <div className="detail-page">
      <h1>Accident Details</h1>

      <div className="detail-card">

        <p><strong>ID:</strong> {accident.id}</p>

        <p><strong>Date:</strong> {accident.date}</p>

        <p><strong>Location:</strong> {accident.location}</p>

        <p><strong>Aircraft:</strong> {accident.aircraft_type}</p>

        <p><strong>Severity:</strong> {accident.severity}</p>

        <p><strong>Fatalities:</strong> {accident.fatalities}</p>

        <p><strong>Latitude:</strong> {accident.latitude}</p>

        <p><strong>Longitude:</strong> {accident.longitude}</p>

      </div>
    </div>
  );
}