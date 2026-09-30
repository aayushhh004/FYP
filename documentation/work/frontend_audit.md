# WorkBloom frontend audit and execution evidence

Reviewed and executed on 30 September 2026. This note describes the current active React interface; no application source files were changed.

## Active interface and scope

`frontend/src/main.jsx` mounts `App.jsx`. `App.jsx` imports and renders four pages only: `Auth`, `Assessment`, `Results`, and `History`. `Dashboard.jsx`, `Profile.jsx`, and `Manager.jsx` remain in the source tree but are not imported or routed by the active application. Do not describe dashboard charts, profile editing, manager invitations, or manager views as available in the current UI. Older components and backend endpoints may still exist independently.

App state manages user, saved assessments, selected assessment, form answers, readiness, and errors. Hash URLs distinguish registration and login; the authenticated form uses `#/predict`. This is a small state-driven single-page application, without a router dependency.

## User workflow

1. Open WorkBloom: a loading state is shown while `/api/auth/me` checks the HttpOnly session cookie. A successful restore also fetches saved assessments. An unauthenticated user sees sign-in; the create-account link opens registration.
2. Registration collects full name, email, password, and confirmation. Frontend validation requires a name of at least two characters, an email pattern, a password of at least eight characters, and matching confirmation. The API also validates these fields. Password visibility can be toggled.
3. Sign in or register: the app fetches `/api/assessments`, clears the form, and shows the six-input prediction form plus the collapsible previous-results list.
4. Fill all six fields and submit. The numeric fields are converted to numbers in the request. A busy state disables the fieldset and changes the button to “Calculating and saving...”. The API creates and returns a saved assessment containing inputs, prediction, advice, and model metadata.
5. The result page shows the score to two decimal places on a 0–1 scale, a score-band label, three practical suggestions, and an expandable input/model-information section. The UI explicitly says the estimate is neither a diagnosis nor a percentage probability; its advice bands are project rules rather than clinical thresholds.
6. Back to prediction form retains the current form answers. Open “Previous results” to reopen an assessment. Sign out clears in-memory account data. After logging in again, saved results persist while the form starts empty.
7. Delete result opens inline confirmation. Cancel sends no delete request. Delete permanently calls the API; success removes the row and announces “Result deleted.” Failure leaves the assessment available and displays the error. The confirmation has a labeled group, disabled busy controls, and focus management.

## Six fields

| Field | UI input and range | Meaning stated by the UI |
|---|---|---|
| Gender | Required select: Female, Male | Dataset category |
| Company type | Required select: Product, Service | Dataset category |
| Work-from-home setup available | Required select: Yes, No | Availability of home-working setup |
| Designation code | Required select: integers 0–5 | Higher codes indicate higher organizational levels; dataset codes do not map to particular job titles |
| Resource allocation | Required numeric input: integers 1–10 | Working hours assigned, as described in the active interface |
| Mental fatigue | Required numeric input: 0–10, step 0.1 | 0 means none; 10 means very high fatigue |

Do not invent weekly questionnaires, sleep fields, overtime inputs, workload surveys, role-based controls, registration verification emails, password-reset flows, or admin features: these are not present in the active interface.

## UI behavior and integration

The fetch helper sends cookies with `credentials: include`, imposes a 20-second timeout, converts server validation errors to readable messages, and dispatches an unauthorized event for expired authenticated API requests. Session tokens and passwords are not stored in browser storage. Browser numeric constraints prevent invalid form submission; API validation remains necessary. Failed prediction requests retain the user's answers.

The interface uses reusable labels, field hints, error notices, native details/summary controls, loading states, Lucide icons, CSS, and responsive layouts. The browser suite checks for horizontal overflow in form and deletion views on desktop and mobile; this does not establish a complete accessibility audit.

## Executed validation

### Production build

Command: `npm run build` from `frontend`.

Result: PASS; Vite 7.3.6, 1,587 modules transformed, completed in 13.86 seconds. Produced `dist/index.html` (0.69 kB), CSS (27.70 kB), and JavaScript (240.79 kB); gzip estimates were 0.42, 7.04, and 76.16 kB respectively. An initial sandboxed attempt could not spawn esbuild (`EPERM`); the same build completed after local-process execution was permitted. This was an environment restriction, not an application build failure.

### Existing automated browser tests

Command: `npm test -- --reporter=line --output=../documentation/work/browser-test-results` from `frontend`.

Result: **6 passed in 33.3 seconds**, using two workers and the existing `frontend/playwright.config.js`. Tests used a generated `data/tests/browser-<UUID>.sqlite3`, API port 8001, frontend port 5180, and synthetic accounts. The application's normal database was not used.

| Existing scenario | Desktop Chrome | iPhone 13 dimensions with Chromium |
|---|---|---|
| Form prediction, advice saving, retained answers, result reopening, logout/login persistence | Pass | Pass |
| Delete confirmation and cancellation, simulated 503 error, successful deletion, persistence after reload | Pass | Pass |
| Out-of-range fatigue prevents prediction; simulated model-unavailable response retains answers | Pass | Pass |

Full run output: `documentation/work/frontend-tests.log`. The PowerShell log represents stderr INFO/warning text as NativeCommandError records, but the Playwright process returned exit code 0 and all checks passed. These records are not test failures. `frontend/tests/api.spec.js` contains comments only; API/database tests are separate Python tests and are outside this audit.

### Screenshot acquisition

Command: `node ./node_modules/@playwright/test/cli.js test --config=../documentation/work/capture.config.cjs` from `frontend`.

Result: **1 capture journey passed in 12.7 seconds**. Its purpose was to produce documentation images, not to increase the reported existing-suite test count. It started its own servers after the existing tests had stopped, used a separately generated SQLite database under `documentation/work`, registered a disposable synthetic account, and ran the actual stored model. No API response was mocked for these images.

Capture timestamp: `2026-09-30T07:38:39.853Z`. Desktop viewport 1440 × 1000; timezone Asia/Kathmandu. All screenshots are actual application captures, not mockups. Full provenance is in `screenshot-provenance.json`; captured account credentials are excluded. The disposable screenshot database was removed after capture. Both Playwright server sets were owned by their respective runs and were stopped on completion.

Screenshots in `documentation/assets`:

| Filename | Suggested report caption |
|---|---|
| `ui-login.png` | WorkBloom sign-in interface |
| `ui-registration.png` | Account registration interface |
| `ui-assessment.png` | Six-field burnout prediction form with illustrative input values |
| `ui-result.png` | Stored burnout prediction and rule-based recommendations |
| `ui-result-details.png` | Saved input values and model provenance displayed with the prediction |
| `ui-history.png` | Previous results available for review or deletion |
| `ui-delete-confirmation.png` | Confirmation before deleting a saved result |

Illustrative input: Female, Service, WFH Yes, designation 2, resource allocation 5, mental fatigue 6.5. Actual prediction: **0.49694748576279796**, displayed **0.50 / 1**. Band: **Middle score**. Model: **Histogram Gradient Boosting**, version **20260916T150447407352Z**. This is one synthetic example, not a real employee outcome or a model evaluation metric.

Installed package versions observed locally: Node 24.11.1; npm 11.6.2; React 19.3.0; Vite 7.3.6; Playwright 1.63.0. `package.json` declares compatible version ranges (React ^19.2.0, Vite ^7.2.0, Playwright ^1.56.0), so distinguish declared ranges from installed versions if reporting versions.
