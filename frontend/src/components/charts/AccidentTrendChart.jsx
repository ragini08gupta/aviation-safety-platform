import {
    ResponsiveContainer,
    LineChart,
    Line,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
  } from "recharts";
  
  import { dashboardData } from "../../data/dashboardData";
  
  export default function AccidentTrendChart() {
    return (
      <ResponsiveContainer width="100%" height={300}>
        <LineChart data={dashboardData.trends}>
          <CartesianGrid strokeDasharray="3 3" />
  
          <XAxis dataKey="year" />
  
          <YAxis />
  
          <Tooltip />
  
          <Line
            type="monotone"
            dataKey="accidents"
            stroke="#2563eb"
            strokeWidth={3}
          />
        </LineChart>
      </ResponsiveContainer>
    );
  }