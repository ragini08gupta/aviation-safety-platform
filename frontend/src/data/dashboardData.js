export const dashboardData = {
    summary: {
      totalAccidents: 12847,
      fatalAccidents: 3478,
      averageFatalities: 2.4,
      survivalRate: "73%",
    },
  
    trends: [
      { year: "2019", accidents: 1320 },
      { year: "2020", accidents: 1198 },
      { year: "2021", accidents: 1344 },
      { year: "2022", accidents: 1467 },
      { year: "2023", accidents: 1512 },
    ],
  
    causes: [
      { cause: "Pilot Error", count: 38 },
      { cause: "Mechanical Failure", count: 27 },
      { cause: "Weather", count: 18 },
      { cause: "Bird Strike", count: 9 },
      { cause: "Other", count: 8 },
    ],
  
    recentAccidents: [
      {
        id: 101,
        date: "2024-02-11",
        location: "Dallas, TX",
        aircraft: "Boeing 737",
        severity: "Fatal",
      },
      {
        id: 102,
        date: "2024-03-08",
        location: "Denver, CO",
        aircraft: "Cessna 172",
        severity: "Minor",
      },
      {
        id: 103,
        date: "2024-04-17",
        location: "Phoenix, AZ",
        aircraft: "Airbus A320",
        severity: "Serious",
      },
      {
        id: 104,
        date: "2024-05-22",
        location: "Seattle, WA",
        aircraft: "Boeing 787",
        severity: "Minor",
      },
      {
        id: 105,
        date: "2024-06-05",
        location: "Miami, FL",
        aircraft: "Embraer E175",
        severity: "Fatal",
      },
    ],
  };