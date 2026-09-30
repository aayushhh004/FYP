# WorkBloom frontend

React + Vite + CSS. Sign in, fill one six-field form, see the prediction and recommendations. Results are saved by the Python API to `../data/workbloom.sqlite3`. SQLite is configured automatically when the backend starts.

Run `npm run dev` here and `.\.venv\Scripts\python.exe -B api.py` from the project root in another terminal. Open http://localhost:5173.

`npm run build` creates the production build. `npm test` checks desktop and mobile workflows against a separate SQLite test database. See the root README for the complete explanation.
