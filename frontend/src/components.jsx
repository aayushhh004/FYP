import {
  ArrowUpRight,
  Sprout,
  ArrowRight,
  Check,
  ShieldCheck,
} from "lucide-react";
import { formatDate } from "./data/dates.js";

export function Brand({ onHome }) {
  return (
    <a className="brand" href="#/predict" aria-label="WorkBloom home" onClick={event => {
      if (onHome) { event.preventDefault(); onHome(); }
    }}>
      <span className="brand-mark">
        <Sprout size={24} strokeWidth={1.7} />
      </span>
      <span>
        work<span className="brand-light">bloom</span>
        <span className="brand-dot">.</span>
      </span>
    </a>
  );
}

export function Tag({ children, tone = "" }) {
  return <span className={"tag " + tone}>{children}</span>;
}

export function PageHeading({ eyebrow, title, children, action }) {
  return (
    <div className="page-heading">
      <div>
        <div className="eyebrow">{eyebrow}</div>
        <h1>{title}</h1>
        <p>{children}</p>
      </div>
      {action}
    </div>
  );
}

export function ErrorNotice({ children }) {
  return children ? (
    <div className="error-notice" role="alert">
      {children}
    </div>
  ) : null;
}

export function Loading({ text = "Loading your workspace…" }) {
  return (
    <div className="loading" role="status">
      <span className="spinner" />
      {text}
    </div>
  );
}

export function Field({ label, name, error, hint, children }) {
  return (
    <div className="field">
      <label htmlFor={name}>{label}</label>
      {children}
      {hint && <small id={name + "-hint"}>{hint}</small>}
      {error && (
        <span className="field-error" id={name + "-error"}>
          {error}
        </span>
      )}
    </div>
  );
}

export function StatCard({
  icon: Icon,
  label,
  value,
  unit,
  detail,
  accent = "",
}) {
  return (
    <article className="card stat-card">
      <div className="stat-top">
        <span>{label}</span>
        <span className={"icon-box " + accent}>
          <Icon size={19} strokeWidth={1.7} />
        </span>
      </div>
      <div className="stat-value">
        {value}
        <span>{unit}</span>
      </div>
      <div className="stat-detail">{detail}</div>
    </article>
  );
}

export function Botanical() {
  return (
    <svg className="botanical" viewBox="0 0 300 240" aria-hidden="true">
      <circle cx="154" cy="117" r="98" fill="#e2e9c7" />
      <circle cx="252" cy="56" r="8" fill="#d8be7d" />
      <circle cx="42" cy="173" r="5" fill="#9fb393" />
      <path
        d="M148 211C149 163 161 109 207 55M147 205C144 155 104 127 79 89M153 178C176 161 207 143 232 113"
        fill="none"
        stroke="#47654b"
        strokeWidth="3"
        strokeLinecap="round"
      />
      <path
        d="M174 109C160 76 180 43 217 39C219 71 205 99 174 109Z"
        fill="#758e61"
      />
      <path
        d="M156 151C169 117 198 108 222 117C207 146 185 158 156 151Z"
        fill="#a2b887"
      />
      <path
        d="M139 161C103 163 77 138 80 109C111 112 137 131 139 161Z"
        fill="#587552"
      />
      <path
        d="M119 135C125 103 110 75 75 69C72 99 89 125 119 135Z"
        fill="#a6b589"
      />
      <path
        d="M194 149C200 119 220 100 249 98C251 125 225 149 194 149Z"
        fill="#789865"
      />
      <path d="M112 197H185L174 231H123Z" fill="#d3b18d" />
      <path
        d="M112 197H185"
        stroke="#a18465"
        strokeWidth="4"
        strokeLinecap="round"
      />
      <path d="m45 64 4-10 4 10 10 4-10 4-4 10-4-10-10-4Z" fill="#b6a575" />
    </svg>
  );
}

export function TrendChart({ entries, range = 6 }) {
  const data = entries.slice(0, range).reverse();
  if (!data.length)
    return (
      <p className="empty">
        Your trends will appear after your first weekly entry.
      </p>
    );
  const x = (i) => 45 + i * (530 / Math.max(data.length - 1, 1));
  const y = (score) => 176 - score * 14;
  const points = data
    .map((entry, i) => x(i) + "," + y(entry.mental_fatigue))
    .join(" ");
  return (
    <div className="trend-chart">
      <svg
        viewBox="0 0 620 222"
        role="img"
        aria-label={
          "Mental fatigue trend: " +
          data
            .map(
              (entry) =>
                formatDate(entry.week) +
                ", " +
                entry.mental_fatigue +
                " out of 10",
            )
            .join("; ")
        }
      >
        <defs>
          <linearGradient id="chartFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#82a581" stopOpacity=".27" />
            <stop offset="100%" stopColor="#82a581" stopOpacity="0" />
          </linearGradient>
        </defs>
        {[0, 2, 4, 6, 8, 10].map((value) => (
          <g key={value}>
            <line
              x1="45"
              x2="590"
              y1={y(value)}
              y2={y(value)}
              stroke="#e9ede6"
              strokeDasharray="4 5"
            />
            <text x="13" y={y(value) + 4} fill="#8b958a" fontSize="11">
              {value}
            </text>
          </g>
        ))}
        <polygon
          points={"45,176 " + points + " " + x(data.length - 1) + ",176"}
          fill="url(#chartFill)"
        />
        <polyline
          points={points}
          fill="none"
          stroke="#638866"
          strokeWidth="3"
          strokeLinejoin="round"
        />
        {data.map((entry, i) => (
          <g key={entry.id}>
            <circle
              cx={x(i)}
              cy={y(entry.mental_fatigue)}
              r="5"
              fill="#fff"
              stroke="#638866"
              strokeWidth="2"
            />
            <text
              x={x(i)}
              y="210"
              fill="#778274"
              fontSize="11"
              textAnchor="middle"
            >
              {formatDate(entry.week)}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
}

export function EntryTable({ entries }) {
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Week of</th>
            <th>Resource allocation</th>
            <th>Mental fatigue</th>
            <th>Burn Rate</th>
            <th>Source</th>
            <th>
              <span className="sr-only">Result</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {entries.map((entry) => (
            <tr key={entry.id}>
              <td>
                <strong>{formatDate(entry.week, { year: "numeric" })}</strong>
              </td>
              <td>{entry.resource_allocation} / 10</td>
              <td>
                {entry.mental_fatigue} <span className="muted">/ 10</span>
              </td>
              <td>{entry.prediction.toFixed(2)}</td>
              <td>
                <Tag tone={entry.source === "api" ? "" : "neutral"}>
                  {entry.source === "api" ? "Model prediction" : "Demo"}
                </Tag>
              </td>
              <td>
                <a
                  className="table-link"
                  href={"#/results/" + entry.id}
                  aria-label={"View result for " + formatDate(entry.week)}
                >
                  <ArrowUpRight size={18} />
                </a>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function GentleReminder() {
  return (
    <article className="reminder">
      <span className="icon-box">
        <Sprout size={21} />
      </span>
      <div>
        <h3>Small pauses. Meaningful change.</h3>
        <p>
          A short break is a good place to start. Make a little room for
          yourself today.
        </p>
      </div>
      <span className="reminder-check">
        <Check size={19} />
      </span>
    </article>
  );
}

export function PrivacyNote() {
  return (
    <p className="privacy-note">
      <ShieldCheck size={15} /> Entries are kept in this browser tab, not sent
      to a manager.
    </p>
  );
}

export function EmptyState({
  title,
  children,
  href = "#/assessment",
  action = "Add a weekly entry",
}) {
  return (
    <div className="card empty-state">
      <Sprout size={40} />
      <h2>{title}</h2>
      <p>{children}</p>
      <a className="button primary" href={href}>
        {action}
        <ArrowRight size={17} />
      </a>
    </div>
  );
}
