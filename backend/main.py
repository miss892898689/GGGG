from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import engine, Base
from routers import holdings, market, signals

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Stock Trading Decision Support Tool")

# Allow CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(holdings.router, prefix="/api/holdings", tags=["holdings"])
app.include_router(market.router, prefix="/api/market", tags=["market"])
app.include_router(signals.router, prefix="/api/signals", tags=["signals"])

@app.get("/")
def read_root():
    return {"message": "Stock Trading Decision Support Tool API is running"}
