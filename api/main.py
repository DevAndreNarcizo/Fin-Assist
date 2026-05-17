from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routers import auth, transactions, ml


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="Fin-Assist API",
    description="Financial management API with ML-powered predictions, anomaly detection, and transaction categorization.",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(transactions.router)
app.include_router(ml.router)


@app.get("/")
async def root():
    return {
        "name": "Fin-Assist API",
        "version": "2.0.0",
        "docs": "/docs",
        "author": "Andre Narcizo",
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}
