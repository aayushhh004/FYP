import { useState } from "react";
import { ArrowRight, Eye, EyeOff, Check, Leaf } from "lucide-react";
import { Brand, Botanical, ErrorNotice, Field } from "../components.jsx";
import { apiRequest } from "../services/api.js";
import { validateAuth } from "../validation.js";

export default function Auth({ registering, onLogin }) {
  const [values, setValues] = useState({
    name: "",
    email: "",
    password: "",
    confirm: "",
  });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState("");
  const [busy, setBusy] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  function change(event) {
    setValues({ ...values, [event.target.name]: event.target.value });
    setErrors({ ...errors, [event.target.name]: "" });
  }
  async function submit(event) {
    event.preventDefault();
    const nextErrors = validateAuth(values, registering);
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length) return;
    setBusy(true);
    setServerError("");
    try {
      const body = { email: values.email.trim(), password: values.password };
      if (registering) body.name = values.name.trim();
      const result = await apiRequest(
        registering ? "/auth/register" : "/auth/login",
        { method: "POST", body },
      );
      await onLogin(result.user);
    } catch (error) {
      setServerError(error.message);
    } finally {
      setBusy(false);
    }
  }

  const input = (name, label, type, placeholder) => (
    <Field name={name} label={label} error={errors[name]}>
      <input
        id={name}
        name={name}
        value={values[name]}
        onChange={change}
        type={type}
        placeholder={placeholder}
        maxLength={name === "name" ? 80 : name === "email" ? 254 : 128}
        autoComplete={
          name === "confirm"
            ? "new-password"
            : name === "password"
              ? registering
                ? "new-password"
                : "current-password"
              : name
        }
        aria-invalid={Boolean(errors[name])}
        aria-describedby={errors[name] ? name + "-error" : undefined}
      />
    </Field>
  );
  return (
    <div className="auth-page">
      <section className="auth-story">
        <Brand />
        <div className="auth-story-content">
          <span className="eyebrow">
            <Leaf size={15} /> A LITTLE CARE GOES A LONG WAY
          </span>
          <h1>
            Good work starts
            <br />
            with a healthier you.
          </h1>
          <p>
            A space to check in, notice your patterns, and make wellbeing part
            of your working week.
          </p>
          <Botanical />
          <div className="auth-promises">
            <span>
              <Check size={16} /> One simple prediction form
            </span>
            <span>
              <Check size={16} /> Saved results and practical suggestions
            </span>
          </div>
        </div>
        <span className="auth-footer">WORKBLOOM · GROW AT YOUR OWN PACE</span>
      </section>
      <main className="auth-form-side">
        <div className="auth-switch">
          {registering ? "Already have an account?" : "New to WorkBloom?"}{" "}
          <a href={registering ? "#/login" : "#/register"}>
            {registering ? "Sign in" : "Create an account"}{" "}
            <ArrowRight size={14} />
          </a>
        </div>
        <div className="auth-form-wrap">
          <Tagline registering={registering} />
          <ErrorNotice>{serverError}</ErrorNotice>
          <form onSubmit={submit} noValidate>
            <fieldset disabled={busy}>
              {registering && input("name", "Full name", "text", "Hari Bahadur")}
              {input("email", "Email address", "email", "hari@gmail.com")}
              <div className="password-field">
                {input(
                  "password",
                  "Password",
                  showPassword ? "text" : "password",
                  "At least 8 characters",
                )}
                <button
                  className="password-toggle"
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
              {registering &&
                input(
                  "confirm",
                  "Confirm password",
                  "password",
                  "Re-enter your password",
                )}
              <ErrorNotice>
                {Object.keys(errors).some((key) => errors[key])
                  ? "Please check the highlighted fields."
                  : ""}
              </ErrorNotice>
              <button className="button primary full-width" disabled={busy}>
                {busy ? (
                  <>
                    <span className="spinner" /> Opening your workspace…
                  </>
                ) : (
                  <>
                    {registering ? "Create account" : "Sign in"}
                    <ArrowRight size={18} />
                  </>
                )}
              </button>
            </fieldset>
          </form>
          <p className="auth-small">
            Your first step toward a more balanced working week.
          </p>
        </div>
        <footer>Employee Wellbeing and Burnout Prediction System</footer>
      </main>
    </div>
  );
}

function Tagline({ registering }) {
  return (
    <>
      <div className="eyebrow">YOUR WELLBEING, IN FOCUS</div>
      <h1>{registering ? "Room to grow." : "Welcome back."}</h1>
      <p className="auth-intro">
        {registering
          ? "Start a little habit that makes a big difference."
          : "Take a breath. Let’s see how your week is going."}
      </p>
    </>
  );
}
