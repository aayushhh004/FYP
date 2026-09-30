import { PageHeading } from "../components.jsx";

export default function Results({ entry, onBack }) {
  return <>
    <button className="text-link back-link" onClick={onBack}>Back to prediction form</button>
    <PageHeading eyebrow="SAVED TO YOUR ACCOUNT" title="Your result" />
    <section className="card simple-result">
      <p>Estimated burnout score</p>
      <strong className="burn-value">{entry.prediction.toFixed(2)}<span className="burn-denominator"> / 1</span></strong>
      <p>Scale: 0 to 1. Higher values indicate higher estimated burnout.</p>
      <h2>{entry.recommendations.level}</h2>
      <p>This is a model estimate, not a diagnosis or a percentage probability.</p>
      <p className="form-caption">The displayed score is rounded. Suggestions use the unrounded value.</p>
    </section>
    <section className="card saved-results">
      <h2>Recommended next steps</h2>
      <ul className="advice-list">{entry.recommendations.items.map(item => <li key={item}>{item}</li>)}</ul>
      <p className="form-caption">These are general work-planning suggestions based on project rules: lower than 0.3, 0.3 to below 0.6, and 0.6 or above. These ranges are not clinical thresholds.</p>
    </section>
    <details className="card saved-results">
      <summary>View the information used</summary>
      <dl className="result-facts">{[
        ["Gender", entry.gender], ["Company type", entry.company_type],
        ["Work-from-home setup", entry.wfh_setup], ["Designation code", entry.designation],
        ["Resource allocation", entry.resource_allocation], ["Mental fatigue", entry.mental_fatigue],
        ["Trained model", entry.model_name], ["Model version", entry.model_version],
      ].map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
    </details>
  </>;
}
