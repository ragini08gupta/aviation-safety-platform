export default function AccidentPopup({ accident }) {
    return (
      <>
        <strong>{accident.location}</strong>
        <br />
        Date: {accident.date}
        <br />
        Aircraft: {accident.aircraft_type}
        <br />
        Severity: {accident.severity}
        <br />
        Fatalities: {accident.fatalities}
      </>
    );
  }