import { useEffect, useState } from "react";
import { Brand, Loading, ErrorNotice } from "./components.jsx";
import { apiRequest } from "./services/api.js";
import Auth from "./pages/Auth.jsx";
import Assessment from "./pages/Assessment.jsx";
import Results from "./pages/Results.jsx";
import History from "./pages/History.jsx";

const emptyInputs = () => ({ gender: "", company_type: "", wfh_setup: "", designation: "", resource_allocation: "", mental_fatigue: "" });

export default function App() {
  const [user, setUser] = useState(null);
  const [entries, setEntries] = useState([]);
  const [selected, setSelected] = useState(null);
  const [values, setValues] = useState(emptyInputs);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState("");
  const [registering, setRegistering] = useState(location.hash === "#/register");

  async function loggedIn(account) {
    const result = await apiRequest("/assessments");
    setEntries(result.assessments);
    setUser(account);
    setValues(emptyInputs());
    setSelected(null);
    setError("");
    location.hash = "/predict";
  }
  async function restore() {
    setReady(false);
    setError("");
    try {
      const result = await apiRequest("/auth/me");
      await loggedIn(result.user);
    } catch (error) {
      if (error.status !== 401) setError(error.message);
    } finally { setReady(true); }
  }
  useEffect(() => {
    restore();
    const route = () => setRegistering(location.hash === "#/register");
    const expired = () => {
      setUser(null); setEntries([]); setSelected(null);
      setValues(emptyInputs());
      location.hash = "/login";
    };
    window.addEventListener("hashchange", route);
    window.addEventListener("workbloom:unauthorized", expired);
    return () => {
      window.removeEventListener("hashchange", route);
      window.removeEventListener("workbloom:unauthorized", expired);
    };
  }, []);
  async function logout() {
    try {
      await apiRequest("/auth/logout", { method: "POST" });
      setUser(null); setEntries([]); setSelected(null); setError("");
      setValues(emptyInputs());
      location.hash = "/login";
    } catch (error) { setError(error.message); }
  }
  function saved(entry) {
    setEntries(previous => [entry, ...previous]);
    setSelected(entry);
    window.scrollTo(0, 0);
  }
  function goHome() {
    setSelected(null);
    location.hash = "/predict";
    window.scrollTo(0, 0);
  }
  async function deleteSaved(id) {
    await apiRequest(`/assessments/${encodeURIComponent(id)}`, { method: "DELETE" });
    setEntries(previous => previous.filter(entry => entry.id !== id));
  }
  if (!ready) return <Loading text="Opening WorkBloom..." />;
  if (!user && error) return <main className="simple-app"><Brand /><ErrorNotice>{error}</ErrorNotice><button className="button primary" onClick={restore}>Try again</button></main>;
  if (!user) return <Auth key={String(registering)} registering={registering} onLogin={loggedIn} />;
  return <div className="simple-app">
    <header className="simple-header"><Brand onHome={goHome} /><button className="button secondary" onClick={logout}>Sign out</button></header>
    <main>
      <ErrorNotice>{error}</ErrorNotice>
      {selected ? <Results entry={selected} onBack={goHome} /> : <>
        <Assessment values={values} onChange={setValues} onSave={saved} />
        <History entries={entries} onOpen={setSelected} onDelete={deleteSaved} />
      </>}
    </main>
    <footer className="app-footer">WorkBloom | Your results are saved privately to your account.</footer>
  </div>;
}
