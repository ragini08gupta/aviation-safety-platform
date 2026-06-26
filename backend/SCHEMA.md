# NTSB Aviation Data Schema

| API Field Name   | Raw CSV Column         | Type   | Notes                                      |
|------------------|------------------------|--------|--------------------------------------------|
| id               | Event.Id               | string | Unique accident ID                         |
| accident_number  | Accident.Number        | string | Secondary ID                               |
| date             | Event.Date             | string | Format: YYYY-MM-DD                         |
| location         | Location               | string | City, State — 52 nulls                     |
| country          | Country                | string | 226 nulls, default "United States"         |
| lat              | Latitude               | float  | 54,507 nulls — skip for map markers        |
| lon              | Longitude              | float  | 54,516 nulls — skip for map markers        |
| airport_code     | Airport.Code           | string | Often null (38k missing)                   |
| airport_name     | Airport.Name           | string | Often null (36k missing)                   |
| severity         | Injury.Severity        | string | e.g. "Fatal(2)", "Non-Fatal", "Incident"   |
| aircraft_damage  | Aircraft.damage        | string | Destroyed / Substantial / Minor            |
| aircraft_type    | Aircraft.Category      | string | 56k nulls — Airplane / Helicopter / etc    |
| make             | Make                   | string | Manufacturer, e.g. "Cessna"                |
| model            | Model                  | string | e.g. "172S"                                |
| engines          | Number.of.Engines      | int    | 6k nulls — treat as 0                      |
| engine_type      | Engine.Type            | string | Reciprocating / Turbo Fan / etc            |
| flight_purpose   | Purpose.of.flight      | string | Personal / Instructional / etc             |
| fatalities       | Total.Fatal.Injuries   | int    | 11k nulls — treat as 0                     |
| serious_injuries | Total.Serious.Injuries | int    | 12k nulls — treat as 0                     |
| minor_injuries   | Total.Minor.Injuries   | int    | 11k nulls — treat as 0                     |
| uninjured        | Total.Uninjured        | int    | treat nulls as 0                           |
| weather          | Weather.Condition      | string | VMC / IMC / UNK                            |
| phase            | Broad.phase.of.flight  | string | Takeoff / Landing / Cruise etc — 27k nulls |
| report_status    | Report.Status          | string | Probable Cause / Preliminary               |

## Key Notes for Intern A
- Dates are already YYYY-MM-DD strings
- Severity comes as "Fatal(2)" not just "Fatal" — we will normalize this to "Fatal" in cleaning
- lat/lon is missing for ~61% of records — map will only show the subset that has coordinates
- All null injury counts should be displayed as 0