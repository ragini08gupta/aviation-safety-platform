import { useMemo, useState } from "react";
import { mapData } from "../data/mapData";

export default function useSearch() {
  const [query, setQuery] = useState("");
  const [severity, setSeverity] = useState("");
  const [aircraft, setAircraft] = useState("");

  const results = useMemo(() => {
    return mapData.filter((accident) => {
      const matchesQuery =
        accident.location.toLowerCase().includes(query.toLowerCase()) ||
        accident.aircraft_type.toLowerCase().includes(query.toLowerCase());

      const matchesSeverity =
        severity === "" || accident.severity === severity;

      const matchesAircraft =
        aircraft === "" || accident.aircraft_type === aircraft;

      return matchesQuery && matchesSeverity && matchesAircraft;
    });
  }, [query, severity, aircraft]);

  return {
    query,
    setQuery,
    severity,
    setSeverity,
    aircraft,
    setAircraft,
    results,
  };
}