from contextlib import asynccontextmanager

from fastapi import FastAPI
from routers import leads
from database import db
from routers import auth


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Server start hote hi indexes bana do (pehle se bane hon to kuch nahi hota)
    await db.leads.create_index([("owner_id", 1), ("status", 1)])
    await db.leads.create_index([("owner_id", 1), ("created_at", -1)])
    yield


app = FastAPI(title="LeadPilot AI API", version="0.1.0", lifespan=lifespan)
app.include_router(leads.router)
app.include_router(auth.router)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/hello/{name}")
async def hello(name: str):
    return {"message": f"Namaste {name}"}


@app.get("/db-check")
async def db_check():
    await db.command("ping")
    return {"db": "connected"}