import TimelineCard from "./TimelineCard";
import "../../styles/timeline.css";
export default function Timeline({
  timeline,
}) {

  return (

    <div>

      {timeline.length > 0 ? (

        timeline.map((accident) => (

          <TimelineCard
            key={accident.id}
            accident={accident}
          />

        ))

      ) : (

        <h3
          style={{
            textAlign: "center",
            marginTop: "40px",
          }}
        >
          No accidents found.
        </h3>

      )}

    </div>

  );

}