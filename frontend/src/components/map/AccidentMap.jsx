import { MapContainer, TileLayer, Marker, Popup } from "react-leaflet";
import { mapData } from "../../data/mapData";
import AccidentPopup from "./AccidentPopup";

export default function AccidentMap() {
  return (
    <MapContainer
  center={[20.5937, 78.9629]}
  zoom={5}
  style={{
    height: "600px",
    width: "100%",
  }}
  key="map"
>
      <TileLayer
        attribution="&copy; OpenStreetMap contributors"
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />

      {mapData.map((accident) => (
        <Marker
          key={accident.id}
          position={[accident.latitude, accident.longitude]}
        >
          <Popup>
            <AccidentPopup accident={accident} />
          </Popup>
        </Marker>
      ))}
    </MapContainer>
  );
}