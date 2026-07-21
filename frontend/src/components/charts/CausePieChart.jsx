import {
    PieChart,
    Pie,
    Cell,
    Tooltip,
    Legend,
  } from "recharts";
  
  import "./CausePieChart.css";
  
  export default function CausePieChart({
    data,
    selectedCause,
    setSelectedCause,
  }) {
    return (
      <div className="cause-chart">
  
        <PieChart
          width={500}
          height={350}
        >
  
          <Pie
            data={data}
            dataKey="count"
            nameKey="category"
            outerRadius={120}
            label
            onClick={(entry) =>
              setSelectedCause(entry.category)
            }
          >
  
            {data.map((entry, index) => (
              <Cell
                key={index}
                fill={entry.color}
                opacity={
                  selectedCause === "" ||
                  selectedCause === entry.category
                    ? 1
                    : 0.4
                }
              />
            ))}
  
          </Pie>
  
          <Tooltip />
  
          <Legend />
  
        </PieChart>
  
      </div>
    );
  }