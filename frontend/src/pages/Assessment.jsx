import { useState } from "react";
import { Field, ErrorNotice, PageHeading } from "../components.jsx";
import { apiRequest } from "../services/api.js";

export default function Assessment({ values, onChange, onSave }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  function change(event) {
    onChange({ ...values, [event.target.name]: event.target.value });
    setError("");
  }
  async function submit(event) {
    event.preventDefault(); setBusy(true); setError("");
    try {
      const result = await apiRequest("/assessments", { method: "POST", body: {
        ...values, designation: Number(values.designation),
        resource_allocation: Number(values.resource_allocation),
        mental_fatigue: Number(values.mental_fatigue),
      }});
      onSave(result.assessment);
    } catch (error) { setError(error.message); }
    finally { setBusy(false); }
  }
  const select = (name, label, options, hint) => <Field name={name} label={label} hint={hint}>
    <select id={name} name={name} required value={values[name]} onChange={change} aria-describedby={hint ? name + "-hint" : undefined}>
      <option value="">Choose an option</option>
      {options.map(option => {
        const value = typeof option === "object" ? option.value : option;
        const text = typeof option === "object" ? option.label : option;
        return <option key={value} value={value}>{text}</option>;
      })}
    </select>
  </Field>;
  return <>
    <PageHeading eyebrow="WORKBLOOM" title="Check your burnout score">
      Enter your work details to get a prediction and practical suggestions.
    </PageHeading>
    <form className="card" onSubmit={submit} aria-busy={busy}>
      <fieldset disabled={busy}>
        <div className="prediction-fields">
          {select("gender", "Gender", ["Female", "Male"])}
          {select("company_type", "Company type", ["Product", "Service"])}
          {select("wfh_setup", "Work-from-home setup available", ["Yes", "No"])}
          {select("designation", "Designation code", [{ value: 0, label: "0 - Lowest coded level" }, 1, 2, 3, 4, { value: 5, label: "5 - Highest coded level" }], "Higher codes mean higher organizational levels. ")}
          <Field name="resource_allocation" label="Resource allocation" hint="The number of working hours from 1 to 10">
            <input id="resource_allocation" name="resource_allocation" type="number" min="1" max="10" step="1" required value={values.resource_allocation} onChange={change} aria-describedby="resource_allocation-hint" placeholder="1 to 10" />
          </Field>
          <Field name="mental_fatigue" label="Mental fatigue" hint="0 means no mental fatigue; 10 means very high fatigue.">
            <input id="mental_fatigue" name="mental_fatigue" type="number" min="0" max="10" step="0.1" required value={values.mental_fatigue} onChange={change} aria-describedby="mental_fatigue-hint" placeholder="0 to 10" />
          </Field>
        </div>
        <ErrorNotice>{error}</ErrorNotice>
        <details className="input-explanation">
          <summary>How should I choose these values?</summary>
          <p>Designation uses codes from 0 to 5, with higher numbers indicating higher organizational levels. The dataset does not map these codes to specific job titles.</p>
          <p>
          Resource allocation uses values from 1 to 10 which is the number of working hours you are assigned  .</p>
          <a href="https://www.kaggle.com/datasets/blurredmachine/are-your-employees-burning-out" target="_blank" rel="noreferrer" style={{ textDecoration: "underline" }}>Read the dataset description</a>
        </details>
        <button className="button primary full-width" disabled={busy}>{busy ? "Calculating and saving..." : "Predict my burnout score"}</button>
      </fieldset>
      <p className="form-caption saved-hint">Your inputs, prediction and recommendations are saved automatically.</p>
    </form>
  </>;
}
