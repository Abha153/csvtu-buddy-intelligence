"""
Application entrypoint.

Run locally with:
    uvicorn app.main:app --reload

On boot this:
  1. Creates all tables if they don't exist (safe no-op otherwise).
  2. Optionally seeds demo data (controlled by SEED_DEMO_DATA in .env) so
     the app is immediately explorable after a fresh clone.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.db import Base, SessionLocal, engine
from app.routers import (
    academics,
    admin,
    attendance,
    auth,
    career,
    challenges,
    coach,
    disputes,
    feedback,
    github,
    interview,
    notices,
    opportunities,
    resume,
    risk,
    skill_passport,
    students,
    subjects,
    ws,
)
from app.seed import run_seed

app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered personalized companion for CSVTU students — from university information to individual student action.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    if settings.SEED_DEMO_DATA:
        db = SessionLocal()
        try:
            run_seed(db)
        finally:
            db.close()


@app.get("/")
def root():
    return {"app": settings.APP_NAME, "status": "ok"}


@app.get("/health")
def health():
    return {"status": "healthy"}


app.include_router(auth.router)
app.include_router(students.router)
app.include_router(subjects.router)
app.include_router(notices.router)
app.include_router(attendance.router)
app.include_router(academics.router)
app.include_router(disputes.router)
app.include_router(risk.router)
app.include_router(coach.router)
app.include_router(career.router)
app.include_router(challenges.router)
app.include_router(resume.router)
app.include_router(opportunities.router)
app.include_router(feedback.router)
app.include_router(github.router)
app.include_router(interview.router)
app.include_router(skill_passport.router)
app.include_router(admin.router)
app.include_router(ws.router)
