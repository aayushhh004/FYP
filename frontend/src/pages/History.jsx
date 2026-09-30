import { useRef, useState } from "react";
import { ErrorNotice } from "../components.jsx";

export default function History({ entries, onOpen, onDelete }) {
  const [pending, setPending] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const trigger = useRef(null);
  const summary = useRef(null);

  async function remove(id) {
    setBusy(true); setError("");
    try {
      await onDelete(id);
      setPending(null);
      setMessage("Result deleted.");
      summary.current?.focus();
    } catch (error) { setError(error.message); }
    finally { setBusy(false); }
  }
  function cancel() {
    setPending(null); setError("");
    trigger.current?.focus();
  }
  return <details className="card saved-results">
    <summary ref={summary}>Previous results ({entries.length})</summary>
    <p role="status">{message}</p>
    {entries.length === 0 ? <p>No saved results yet.</p> : <ul className="saved-result-list">
      {entries.map(entry => <li key={entry.id} data-result-id={entry.id}>
        <div className="saved-result-row">
          <button className="text-link" disabled={busy} onClick={() => onOpen(entry)}>
            {new Date(entry.created_at.replace(" ", "T") + "Z").toLocaleString()} - Burnout score {entry.prediction.toFixed(2)} / 1
          </button>
          <button className="button secondary delete-result" disabled={busy} onClick={event => {
            trigger.current = event.currentTarget;
            setPending(entry.id); setError(""); setMessage("");
          }}>Delete result</button>
        </div>
        {pending === entry.id && <div className="delete-confirmation" role="group" aria-label="Confirm result deletion" aria-busy={busy}>
          <p>Delete this saved result? This cannot be undone.</p>
          <ErrorNotice>{error}</ErrorNotice>
          <div className="delete-actions">
            <button className="button secondary" disabled={busy} autoFocus onClick={cancel}>Cancel</button>
            <button className="button danger" disabled={busy} onClick={() => remove(entry.id)}>{busy ? "Deleting..." : "Delete permanently"}</button>
          </div>
        </div>}
      </li>)}
    </ul>}
  </details>;
}
