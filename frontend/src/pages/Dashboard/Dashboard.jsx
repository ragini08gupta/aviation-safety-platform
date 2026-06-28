import "../../styles/dashboard.css";
import AccidentTrendChart from "../../components/charts/AccidentTrendChart";
import AccidentCauseChart from "../../components/charts/AccidentCauseChart";
import RecentAccidentsTable from "../../components/table/RecentAccidentsTable";
import { dashboardData } from "../../data/dashboardData";
import Card from "../../components/ui/Card";
import Section from "../../components/ui/Section";
export default function Dashboard() {
  const { summary } = dashboardData;

  return (
    <div className="dashboard">
      <h1>Dashboard</h1>

      <div className="cards-grid">
        <Card
          title="Total Accidents"
          value={summary.totalAccidents}
        />

        <Card
          title="Fatal Accidents"
          value={summary.fatalAccidents}
        />

        <Card
          title="Average Fatalities"
          value={summary.averageFatalities}
        />

        <Card
          title="Survival Rate"
          value={summary.survivalRate}
        />
      </div>

      <div className="charts-grid">
  <Section title="Accident Trends">
    <AccidentTrendChart />
  </Section>

  <Section title="Accident Causes">
    <AccidentCauseChart />
  </Section>
</div>

<Section title="Recent Accidents">
  <RecentAccidentsTable />
</Section>
    </div>
  );
}