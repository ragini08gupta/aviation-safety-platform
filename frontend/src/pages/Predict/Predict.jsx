import { useState } from "react";
import "../../styles/predict.css";

export default function Predict() {
  const [prediction, setPrediction] = useState(null);

  function handlePredict(e) {
    e.preventDefault();

    // Temporary mock prediction
    setPrediction({
      risk: "High",
      probability: "82%",
      explanation:
        "Based on the selected flight conditions, the predicted accident risk is high.",
    });
  }

  return (
    <div className="predict-page">
      <h1>Accident Risk Prediction</h1>

      <form onSubmit={handlePredict} className="predict-form">

        <label>Aircraft Type</label>
        <input type="text" placeholder="e.g. Boeing 737" />

        <label>Weather</label>
        <input type="text" placeholder="e.g. Rainy" />

        <label>Phase of Flight</label>
        <input type="text" placeholder="e.g. Landing" />

        <label>Country</label>
        <input type="text" placeholder="e.g. India" />

        <button type="submit">
          Predict Risk
        </button>

      </form>

      {prediction && (
        <div className="prediction-card">

          <h2>Prediction Result</h2>

          <p>
            <strong>Risk Level:</strong> {prediction.risk}
          </p>

          <p>
            <strong>Probability:</strong> {prediction.probability}
          </p>

          <p>{prediction.explanation}</p>

        </div>
      )}
    </div>
  );
}