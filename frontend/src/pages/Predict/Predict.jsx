import { useState } from "react";

import "../../styles/predict.css";

import usePrediction from "../../hooks/usePrediction";

export default function Predict(){

const{

prediction,

loading,

error,

predict,

resetPrediction

}=usePrediction();

const[form,setForm]=useState({

aircraft:"",

weather:"",

phase:"",

country:""

});

function handleChange(e){

setForm({

...form,

[e.target.name]:e.target.value

});

}

function handleSubmit(e){

e.preventDefault();

predict(form);

}

return(

<div className="predict-page">

<h1>Accident Severity Predictor</h1>

<form

className="predict-form"

onSubmit={handleSubmit}

>

<label>

Aircraft

</label>

<input

name="aircraft"

value={form.aircraft}

onChange={handleChange}

required

/>

<label>

Weather

</label>

<input

name="weather"

value={form.weather}

onChange={handleChange}

required

/>

<label>

Phase of Flight</label>

<input

name="phase"

value={form.phase}

onChange={handleChange}

required

/>

<label>

Country</label>

<input

name="country"

value={form.country}

onChange={handleChange}

required

/>

<button

disabled={loading}

>

{loading?"Predicting...":"Predict"}

</button>

</form>

{error &&

<p className="prediction-error">

{error}

</p>

}
{prediction &&(

<div className="prediction-card">

<h2>

Prediction Result

</h2>
<p>

Aircraft:

<b>

{form.aircraft}

</b>

</p>

<p>

Weather:

<b>

{form.weather}

</b>

</p>

<p>

Phase:

<b>

{form.phase}

</b>

</p>

<p>

Country:

<b>

{form.country}

</b>

</p>
<p>

Severity

</p>

<h1

style={{

color:

prediction.severity==="Fatal"

? "#dc2626"

:

prediction.severity==="Major"

? "#ea580c"

:

"#16a34a"

}}

>

{prediction.severity}

</h1>

<p>

Model Confidence

</p>

<progress

value={prediction.confidence}

max="100"

/>

<p>

{prediction.confidence}%

</p>

<div className="prediction-buttons">

<button

onClick={()=>{

  resetPrediction();
  
  setForm({
  
  aircraft:"",
  
  weather:"",
  
  phase:"",
  
  country:""
  
  });
  
  }}

type="button"

>

Reset

</button>

</div>

</div>

)}

</div>

);

}