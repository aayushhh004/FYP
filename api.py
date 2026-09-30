"""Authenticated WorkBloom API: accounts, profiles, persistent entries and predictions."""
import json
import logging
import os
import re
import sqlite3
import time
from contextlib import asynccontextmanager
from datetime import date, timedelta
from typing import Literal

from fastapi import FastAPI, Depends, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator
import database
from security import hash_password, verify_password, new_token, token_hash
from predict import predict_details, model_information
from recommendations import recommendations_for

COOKIE = "workbloom_session"
SESSION_SECONDS = 7 * 24 * 60 * 60
ORIGINS = [f"http://{host}:{port}" for host in ("localhost", "127.0.0.1")
           for port in (5173, 4173, 5180, 5181)]
DUMMY_PASSWORD_HASH = hash_password("not-a-user-password")


@asynccontextmanager
async def lifespan(app):
    database.initialize()
    yield


app = FastAPI(title="WorkBloom", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=ORIGINS, allow_credentials=True,
                   allow_methods=["GET", "POST", "PUT", "DELETE"],
                   allow_headers=["Content-Type"])


@app.middleware("http")
async def check_origin(request: Request, call_next):
    if request.method in {"POST", "PUT", "DELETE", "PATCH"}:
        origin = request.headers.get("origin")
        if origin and origin not in ORIGINS:
            return JSONResponse({"detail": "This website is not allowed to submit changes."}, status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Login(InputModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def email_address(cls, value):
        value = value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Enter a valid email address.")
        return value


class Register(Login):
    name: str = Field(min_length=2, max_length=80)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        if len(value.strip()) < 2:
            raise ValueError("Enter your name.")
        return value.strip()


class Profile(InputModel):
    gender: Literal["Female", "Male"]
    company_type: Literal["Product", "Service"]
    wfh_setup: Literal["Yes", "No"]
    designation: int = Field(ge=0, le=5, strict=True)


class WeeklyInputs(InputModel):
    resource_allocation: int = Field(ge=1, le=10, strict=True)
    mental_fatigue: float = Field(ge=0, le=10, allow_inf_nan=False, strict=True)


class EntryInput(WeeklyInputs):
    week: date = Field(default_factory=lambda: date.today() - timedelta(days=date.today().weekday()))
    notes: str = Field(default="", max_length=1000)

    @field_validator("week")
    @classmethod
    def valid_week(cls, value):
        if value > date.today() or value.weekday() != 0:
            raise ValueError("Choose a Monday in the current week or an earlier week.")
        return value


def public_user(row):
    return {name: row[name] for name in ("id", "name", "email")}


def current_user(request: Request):
    with database.connection() as db:
        row = db.execute("""SELECT users.* FROM users JOIN sessions ON users.id=sessions.user_id
                            WHERE sessions.token_hash=? AND sessions.expires_at>?""",
                         (token_hash(request.cookies.get(COOKIE, "")), int(time.time()))).fetchone()
    if row is None:
        raise HTTPException(401, "Please sign in to continue.")
    return public_user(row)


def start_session(db, user_id, response, old_token=""):
    if old_token:
        db.execute("DELETE FROM sessions WHERE token_hash=?", (token_hash(old_token),))
    db.execute("DELETE FROM sessions WHERE expires_at<=?", (int(time.time()),))
    token = new_token()
    db.execute("INSERT INTO sessions (token_hash,user_id,expires_at) VALUES (?,?,?)",
               (token_hash(token), user_id, int(time.time()) + SESSION_SECONDS))
    response.set_cookie(COOKIE, token, httponly=True, samesite="lax",
                        secure=os.environ.get("WORKBLOOM_SECURE_COOKIES") == "1",
                        max_age=SESSION_SECONDS, path="/")


@app.get("/api/health")
def health():
    with database.connection() as db:
        db.execute("SELECT 1")
    return {"status": "ok"}


@app.post("/api/auth/register", status_code=201)
def register(inputs: Register, request: Request, response: Response):
    password_hash = hash_password(inputs.password)
    try:
        with database.connection() as db:
            cursor = db.execute("INSERT INTO users(name,email,password_hash) VALUES (?,?,?)",
                                (inputs.name, inputs.email, password_hash))
            user_id = cursor.lastrowid
            start_session(db, user_id, response, request.cookies.get(COOKIE, ""))
    except database.IntegrityError as error:
        if error.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_UNIQUE:
            raise HTTPException(409, "An account with this email already exists. Sign in instead.") from error
        raise
    return {"user": {"id": user_id, "name": inputs.name, "email": inputs.email}}


@app.post("/api/auth/login")
def login(inputs: Login, request: Request, response: Response):
    now = int(time.time())
    key = token_hash((request.client.host if request.client else "local") + ":" + inputs.email)
    # Failed attempts must commit too, so rate limits persist across requests.
    with database.connection() as db:
        # The upsert holds the SQLite write lock until commit, so requests each
        # check their own incremented count instead of the same earlier count.
        db.execute("""INSERT INTO login_attempts (key,count,reset_at) VALUES (?,1,?)
                      ON CONFLICT(key) DO UPDATE SET
                      count=CASE WHEN reset_at<=? THEN 1 ELSE count+1 END,
                      reset_at=CASE WHEN reset_at<=? THEN ? ELSE reset_at END""",
                   (key, now + 900, now, now, now + 900))
        attempt = db.execute("SELECT count FROM login_attempts WHERE key=?", (key,)).fetchone()
        throttled = attempt["count"] > 10
        row = None if throttled else db.execute("SELECT * FROM users WHERE email=?", (inputs.email,)).fetchone()
    if throttled:
        raise HTTPException(429, "Too many attempts. Please wait 15 minutes and try again.")
    if not verify_password(inputs.password, row["password_hash"] if row else DUMMY_PASSWORD_HASH) or row is None:
        raise HTTPException(401, "Email or password is incorrect.")
    with database.connection() as db:
        db.execute("DELETE FROM login_attempts WHERE key=?", (key,))
        start_session(db, row["id"], response, request.cookies.get(COOKIE, ""))
    return {"user": public_user(row)}


@app.get("/api/auth/me")
def me(user=Depends(current_user)):
    return {"user": user}


@app.post("/api/auth/logout")
def logout(request: Request, response: Response):
    with database.connection() as db:
        db.execute("DELETE FROM sessions WHERE token_hash=?",
                   (token_hash(request.cookies.get(COOKIE, "")),))
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


def profile_for(user_id):
    with database.connection() as db:
        row = db.execute("SELECT * FROM profiles WHERE user_id=?", (user_id,)).fetchone()
    return {key: row[key] for key in Profile.model_fields} if row else None


@app.get("/api/profile")
def get_profile(user=Depends(current_user)):
    return {"profile": profile_for(user["id"])}


@app.put("/api/profile")
def save_profile(inputs: Profile, user=Depends(current_user)):
    with database.connection() as db:
        profile_values = (inputs.gender, inputs.company_type, inputs.wfh_setup, inputs.designation)
        db.execute("""INSERT INTO profiles (user_id,gender,company_type,wfh_setup,designation)
                      VALUES (?,?,?,?,?)
                      ON CONFLICT(user_id) DO UPDATE SET gender=?,
                      company_type=?, wfh_setup=?, designation=?""",
                   (user["id"], *profile_values, *profile_values))
    return {"profile": inputs.model_dump()}


def make_prediction(inputs, user):
    profile = profile_for(user["id"])
    if profile is None:
        raise HTTPException(409, "Save your work profile first.")
    model_inputs = {**profile, "resource_allocation": inputs.resource_allocation,
                    "mental_fatigue": inputs.mental_fatigue}
    try:
        result = predict_details(**model_inputs)
    except Exception as error:
        logging.exception("Saved model prediction failed")
        raise HTTPException(503, "The trained model is unavailable. Check the Python server.") from error
    return result, model_inputs


@app.get("/api/model")
def get_model(user=Depends(current_user)):
    try:
        return model_information()
    except (OSError, ValueError):
        raise HTTPException(503, "No trained model is available. Run train.py first.")


@app.post("/api/predictions")
def prediction(inputs: WeeklyInputs, user=Depends(current_user)):
    result, _ = make_prediction(inputs, user)
    return result


def serialize_entry(row):
    return {**json.loads(row["inputs_json"]), "id": str(row["id"]), "week": row["week"],
            "notes": row["notes"], "prediction": row["prediction"], "source": "api",
            "model_name": row["model_name"], "model_version": row["model_version"],
            "updated_at": row["updated_at"]}


@app.get("/api/entries")
def entries(user=Depends(current_user)):
    with database.connection() as db:
        rows = db.execute("SELECT * FROM entries WHERE user_id=? ORDER BY week DESC", (user["id"],)).fetchall()
    return {"entries": [serialize_entry(row) for row in rows]}


@app.get("/api/entries/{entry_id}")
def entry(entry_id: int, user=Depends(current_user)):
    with database.connection() as db:
        row = db.execute("SELECT * FROM entries WHERE id=? AND user_id=?", (entry_id, user["id"])).fetchone()
    if row is None:
        raise HTTPException(404, "Entry not found.")
    return {"entry": serialize_entry(row)}


@app.post("/api/entries")
def save_entry(inputs: EntryInput, user=Depends(current_user)):
    result, model_inputs = make_prediction(inputs, user)
    encoded = json.dumps(model_inputs)
    with database.connection() as db:
        entry_values = (inputs.resource_allocation, inputs.mental_fatigue, inputs.notes,
                        result["burn_rate"], result["model_name"], result["model_version"], encoded)
        db.execute("""INSERT INTO entries
                      (user_id,week,resource_allocation,mental_fatigue,notes,prediction,
                       model_name,model_version,inputs_json) VALUES (?,?,?,?,?,?,?,?,?)
                      ON CONFLICT(user_id,week) DO UPDATE SET
                      resource_allocation=?,
                      mental_fatigue=?, notes=?,
                      prediction=?, model_name=?,
                      model_version=?, inputs_json=?,
                      updated_at=CURRENT_TIMESTAMP""",
                   (user["id"], inputs.week.isoformat(), *entry_values, *entry_values))
        row = db.execute("SELECT * FROM entries WHERE user_id=? AND week=?",
                         (user["id"], inputs.week.isoformat())).fetchone()
        db.execute("""INSERT INTO prediction_history
                      (entry_id,prediction,model_name,model_version,inputs_json) VALUES (?,?,?,?,?)""",
                   (row["id"], result["burn_rate"], result["model_name"], result["model_version"], encoded))
    return {"entry": serialize_entry(row)}


@app.post("/api/manager-invites")
def create_invite(user=Depends(current_user)):
    token = new_token()
    expires = int(time.time()) + SESSION_SECONDS
    with database.connection() as db:
        db.execute("DELETE FROM manager_invites WHERE user_id=?", (user["id"],))
        db.execute("INSERT INTO manager_invites (token_hash,user_id,expires_at) VALUES (?,?,?)",
                   (token_hash(token), user["id"], expires))
    return {"token": token, "expires_at": expires}


@app.delete("/api/manager-invites")
def revoke_invites(user=Depends(current_user)):
    with database.connection() as db:
        db.execute("DELETE FROM manager_invites WHERE user_id=?", (user["id"],))
    return {"ok": True}


@app.get("/api/manager-invites/{token}")
def shared_summary(token: str):
    with database.connection() as db:
        owner = db.execute("""SELECT users.id, users.name FROM manager_invites
                              JOIN users ON users.id=manager_invites.user_id
                              WHERE token_hash=? AND expires_at>?""", (token_hash(token), int(time.time()))).fetchone()
        if owner is None:
            raise HTTPException(404, "This invite is invalid, expired or revoked.")
        rows = db.execute("""SELECT week,resource_allocation,mental_fatigue,prediction,model_name
                             FROM entries WHERE user_id=? ORDER BY week DESC""", (owner["id"],)).fetchall()
    # Only share the explicitly allowed fields, never email or personal reflections.
    return {"name": owner["name"], "entries": [dict(row) for row in rows]}


class AssessmentInput(Profile, WeeklyInputs):
    """All six model inputs submitted together; no separate profile step."""


def serialize_assessment(row):
    return {**json.loads(row["inputs_json"]), "id": str(row["id"]),
            "prediction": row["prediction"], "model_name": row["model_name"],
            "model_version": row["model_version"], "created_at": row["created_at"],
            "recommendations": json.loads(row["recommendations_json"])}


@app.post("/api/assessments", status_code=201)
def create_assessment(inputs: AssessmentInput, user=Depends(current_user)):
    model_inputs = inputs.model_dump()
    try:
        result = predict_details(**model_inputs)
    except Exception as error:
        logging.exception("Saved model prediction failed")
        raise HTTPException(503, "The trained model is unavailable. Please try again after checking the Python server.") from error
    advice = recommendations_for(result["burn_rate"])
    with database.connection() as db:
        cursor = db.execute("""INSERT INTO assessments
            (user_id,inputs_json,prediction,model_name,model_version,recommendations_json)
            VALUES (?,?,?,?,?,?)""", (user["id"], json.dumps(model_inputs),
            result["burn_rate"], result["model_name"], result["model_version"], json.dumps(advice)))
        row = db.execute("SELECT * FROM assessments WHERE id=?", (cursor.lastrowid,)).fetchone()
    return {"assessment": serialize_assessment(row)}


@app.get("/api/assessments")
def assessments(user=Depends(current_user)):
    with database.connection() as db:
        rows = db.execute("SELECT * FROM assessments WHERE user_id=? ORDER BY id DESC", (user["id"],)).fetchall()
    return {"assessments": [serialize_assessment(row) for row in rows]}


@app.delete("/api/assessments/{assessment_id}")
def delete_assessment(assessment_id: int, user=Depends(current_user)):
    with database.connection() as db:
        deleted = db.execute("DELETE FROM assessments WHERE id=? AND user_id=?",
                             (assessment_id, user["id"]))
        if deleted.rowcount == 0:
            raise HTTPException(404, "Saved result not found.")
    return {"ok": True}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
