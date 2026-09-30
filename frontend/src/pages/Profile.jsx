import { useState } from "react";
import { ArrowRight, Save, Link2 } from "lucide-react";
import { PageHeading, Field, ErrorNotice } from "../components.jsx";
import { apiRequest } from "../services/api.js";

export default function Profile({ profile, onSave }) {
  const [values, setValues] = useState(
    profile || { gender: "", company_type: "", wfh_setup: "", designation: "" },
  );
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [invite, setInvite] = useState("");
  const [message, setMessage] = useState("");
  async function submit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const result = await apiRequest("/profile", {
        method: "PUT",
        body: { ...values, designation: Number(values.designation) },
      });
      onSave(result.profile);
      location.hash = "/assessment";
    } catch (error) {
      setError(error.message);
    } finally {
      setBusy(false);
    }
  }
  async function share(revoke = false) {
    setError("");
    setMessage("");
    setBusy(true);
    try {
      const result = await apiRequest("/manager-invites", {
        method: revoke ? "DELETE" : "POST",
      });
      setInvite(
        revoke ? "" : location.href.split("#")[0] + "#/manager/" + result.token,
      );
      setMessage(
        revoke
          ? "All previous invite links are now revoked."
          : "Link created. It expires in 7 days and replaces any previous link.",
      );
    } catch (error) {
      setError(error.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <PageHeading eyebrow="SET UP ONCE" title="Your work profile">
        Save these four details once. Each weekly check-in then needs only two
        scores.
      </PageHeading>
      <div className="simple-content">
        <form className="card" onSubmit={submit}>
          <fieldset disabled={busy}>
            <div className="form-grid">
              {[
                ["gender", "Gender", ["Female", "Male"]],
                ["company_type", "Company type", ["Product", "Service"]],
                ["wfh_setup", "Work-from-home setup available?", ["Yes", "No"]],
                ["designation", "Designation code", [0, 1, 2, 3, 4, 5]],
              ].map(([name, label, options]) => (
                <Field key={name} name={name} label={label}>
                  <select
                    required
                    id={name}
                    value={values[name]}
                    onChange={(event) =>
                      setValues({ ...values, [name]: event.target.value })
                    }
                  >
                    <option value="">Choose an option</option>
                    {options.map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                </Field>
              ))}
            </div>
            <p className="form-caption">
              These are the training dataset's categories. Designation is a code
              from 0 to 5; job-title mappings are not defined. Gender currently
              supports only the two dataset categories.
            </p>
            <button className="button primary" disabled={busy}>
              <Save size={17} />
              {busy ? "Saving…" : "Save profile & continue"}
              <ArrowRight size={16} />
            </button>
          </fieldset>
        </form>
        <ErrorNotice>{error}</ErrorNotice>
        {profile && (
          <section className="card sharing-card">
            <h2>Share your progress with a manager</h2>
            <p>
              Optional. Anyone with the link can view your name, weekly scores,
              and predictions for 7 days. Your email, profile details, and
              personal notes are never shared.
            </p>
            <div className="form-actions">
              <button
                className="button secondary"
                disabled={busy}
                onClick={() => share()}
              >
                <Link2 size={16} /> Create read-only link
              </button>
              <button
                className="text-button"
                disabled={busy}
                onClick={() => share(true)}
              >
                Revoke all links
              </button>
            </div>
            {invite && (
              <Field label="Manager invite link" name="invite-link">
                <input
                  id="invite-link"
                  readOnly
                  value={invite}
                  onFocus={(event) => event.target.select()}
                />
                <a
                  className="text-link"
                  href={invite}
                  target="_blank"
                  rel="noreferrer"
                >
                  Open shared view
                </a>
              </Field>
            )}
            {message && <p role="status">{message}</p>}
          </section>
        )}
      </div>
    </>
  );
}
