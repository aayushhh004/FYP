import { Activity, BookOpen, Gauge, Plus, ArrowRight } from "lucide-react";
import {
  PageHeading,
  StatCard,
  TrendChart,
  EntryTable,
  Tag,
} from "../components.jsx";

export default function Dashboard({ user, entries, profile }) {
  const latest = entries[0];
  const average = (key) =>
    entries.length
      ? (
          entries.reduce((total, entry) => total + entry[key], 0) /
          entries.length
        ).toFixed(1)
      : "—";
  return (
    <>
      <PageHeading
        eyebrow="YOUR WELLBEING"
        title={"Welcome, " + user.name.split(" ")[0] + "."}
        action={
          <a
            className="button primary"
            href={profile ? "#/assessment" : "#/profile"}
          >
            <Plus size={17} />
            {profile ? "Weekly check-in" : "Set up profile"}
          </a>
        }
      >
        Your scores and predictions, saved in one place.
      </PageHeading>
      {!profile && (
        <div className="demo-notice">
          Start by saving your work profile. You only need to do this once.
        </div>
      )}
      <div className="stats-grid">
        <StatCard
          icon={Activity}
          label="Average mental fatigue"
          value={average("mental_fatigue")}
          unit="/ 10"
          detail="From your saved weekly entries"
        />
        <StatCard
          icon={Gauge}
          label="Average resource allocation"
          value={average("resource_allocation")}
          unit="/ 10"
          detail="From your saved weekly entries"
          accent="sand"
        />
        <StatCard
          icon={BookOpen}
          label="Weekly check-ins"
          value={entries.length}
          unit="saved"
          detail="Available whenever you sign in"
          accent="lilac"
        />
      </div>
      <div className="dashboard-grid">
        <section className="card">
          <div className="card-heading">
            <div>
              <h2>Your wellbeing over time</h2>
              <p>Mental fatigue, out of 10</p>
            </div>
          </div>
          <TrendChart entries={entries} />
        </section>
        <section className="card latest-card">
          <h2>Latest prediction</h2>
          {latest ? (
            <>
              <Tag>Trained model</Tag>
              <div className="prediction-number">
                {latest.prediction.toFixed(3)}
                <span>/ 1</span>
              </div>
              <p className="muted">{latest.model_name}</p>
              <p className="muted">Estimated Burn Rate, not a probability.</p>
              <a className="button secondary" href={"#/results/" + latest.id}>
                View result <ArrowRight size={16} />
              </a>
            </>
          ) : (
            <p>Your first result will appear after a check-in.</p>
          )}
        </section>
      </div>
      <section className="card entries-card">
        <div className="card-heading">
          <h2>Your weekly entries</h2>
          <a className="text-link" href="#/assessment">
            Add or update an entry
          </a>
        </div>
        {entries.length ? (
          <EntryTable entries={entries} />
        ) : (
          <p className="empty">
            No entries yet. Your history starts with your first check-in.
          </p>
        )}
      </section>
    </>
  );
}
