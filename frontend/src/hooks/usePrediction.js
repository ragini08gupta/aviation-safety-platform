import { useState } from "react";

export default function usePrediction() {
  const [prediction, setPrediction] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function predict(formData) {
    setLoading(true);
    setError("");

    try {
      // Simulate backend delay
      await new Promise((resolve) => setTimeout(resolve, 1800));

      const predictions=[

        {
        
        severity:"Minor",
        
        confidence:87
        
        },
        
        {
        
        severity:"Major",
        
        confidence:93
        
        },
        
        {
        
        severity:"Fatal",
        
        confidence:81
        
        }
        
        ];
        
        const response=

await predictAccident(formData);

setPrediction(response.data);

      setPrediction(mock);
    } catch(err){

        setError(
        
        err.response?.data?.error ||
        
        "Prediction failed."
        
        );
        
        }finally {
      setLoading(false);
    }
  }

  function resetPrediction() {
    setPrediction(null);
    setError("");
  }

  return {
    prediction,
    loading,
    error,
    predict,
    resetPrediction,
  };
}