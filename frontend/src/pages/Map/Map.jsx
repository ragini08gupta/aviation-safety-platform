import "../../styles/map.css";
import AccidentMap from "../../components/map/AccidentMap";

export default function Map() {
  return (
    <div className="map-page">
      <h1 className="map-title">Accident Map</h1>
      <AccidentMap />
    </div>
  );
}