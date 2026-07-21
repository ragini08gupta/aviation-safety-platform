import { useMemo, useState } from "react";

import CausePieChart from "../../components/charts/CausePieChart";

import Timeline from "../../components/timeline/Timeline";

import { causeData } from "../../data/causeData";

import { timelineData } from "../../data/timelineData";

export default function Causes() {

  const [selectedCause, setSelectedCause] = useState("");

  const filteredTimeline = useMemo(() => {

    if (selectedCause === "") return timelineData;

    return timelineData.filter(

      accident => accident.cause === selectedCause

    );

  }, [selectedCause]);

  return (

    <div
      style={{
        padding:30,
      }}
    >

      <h1>Cause Breakdown</h1>

      <CausePieChart

        data={causeData}

        selectedCause={selectedCause}

        setSelectedCause={setSelectedCause}

      />

      <h2
        style={{
          marginBottom:20,
        }}
      >
        Timeline
      </h2>

      <Timeline

        timeline={filteredTimeline}

      />

    </div>

  );

}