import { mapData } from "../data/mapData";

export default function useFilterOptions() {
  return {
    countries: [...new Set(mapData.map(a => a.location))],
    aircraftTypes: [...new Set(mapData.map(a => a.aircraft_type))],
    severities: [...new Set(mapData.map(a => a.severity))]
  };
}