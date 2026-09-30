import { useEffect, useState } from "react";
import {
  PageHeading,
  Loading,
  ErrorNotice,
  TrendChart,
  Tag,
} from "../components.jsx";
import { apiRequest } from "../services/api.js";
import { formatDate } from "../data/dates.js";

export default function Manager({ token }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    setData(null);
    setError("");
    apiRequest("/manager-invites/" + encodeURIComponent(token))
      .then((result) => {
        if (active) setData(result);
      })
      .catch((error) => {
        if (active) setError(error.message);
      });
    return () => {
      active = false;
    };
  }, [token]);
  if (error)
    return (
      <>
        <PageHeading title="This invite is unavailable">
          Ask the employee for a new link.
        </PageHeading>
        <ErrorNotice>{error}</ErrorNotice>
      </>
    );
  if (!data) return <Loading text="Loading shared progress…" />;
  return (
    <>
      <PageHeading
        eyebrow="SHARED PROGRESS"
        title={data.name + "'s wellbeing"}
        action={<Tag>Read-only access</Tag>}
      >
        The employee shared this summary with you. Personal notes and profile
        details remain private.
      </PageHeading>
      <section className="card">
        <h2>Mental fatigue over time</h2>
        <TrendChart
          entries={data.entries.map((entry) => ({ ...entry, id: entry.week }))}
        />
      </section>
      <section className="card sharing-card">
        <h2>Weekly summary</h2>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Week of</th>
                <th>Resource allocation</th>
                <th>Mental fatigue</th>
                <th>Burn Rate</th>
              </tr>
            </thead>
            <tbody>
              {data.entries.map((entry) => (
                <tr key={entry.week}>
                  <td>{formatDate(entry.week)}</td>
                  <td>{entry.resource_allocation} / 10</td>
                  <td>{entry.mental_fatigue} / 10</td>
                  <td>{entry.prediction.toFixed(4)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!data.entries.length && (
          <p className="empty">No check-ins have been saved yet.</p>
        )}
      </section>
    </>
  );
}
