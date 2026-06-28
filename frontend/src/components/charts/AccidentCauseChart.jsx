import {
    ResponsiveContainer,
    PieChart,
    Pie,
    Cell,
    Tooltip,
    Legend,
  } from "recharts";
  
  import { dashboardData } from "../../data/dashboardData";
  
  const COLORS = [
    "#2563eb",
    "#16a34a",
    "#f59e0b",
    "#dc2626",
    "#7c3aed",
  ];
  
  export default function AccidentCauseChart() {
    return (
      <ResponsiveContainer width="100%" height={300}>
        <PieChart>
          <Pie
            data={dashboardData.causes}
            dataKey="count"
            nameKey="cause"
            cx="50%"
            cy="50%"
            outerRadius={90}
            label
          >
            {dashboardData.causes.map((entry, index) => (
              <Cell
                key={entry.cause}
                fill={COLORS[index % COLORS.length]}
              />
            ))}
          </Pie>
  
          <Tooltip />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
    );
  }