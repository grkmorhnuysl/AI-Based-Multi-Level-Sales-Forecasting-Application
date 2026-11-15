import os

import psycopg
from fastapi import FastAPI, HTTPException

app = FastAPI(title="Sales Forecasting API", version="0.1.0")


@app.get("/api/v1/health/live")
def liveness():
    return {"status": "alive"}


@app.get("/api/v1/health/ready")
def readiness():
    try:
        with psycopg.connect(
            host=os.getenv("PGHOST", "localhost"),
            dbname=os.getenv("POSTGRES_DB", "sales_forecasting"),
            user=os.getenv("POSTGRES_USER", "sales_forecasting"),
            password=os.getenv("POSTGRES_PASSWORD", ""),
            connect_timeout=2,
        ) as connection:
            connection.execute("SELECT 1")
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error
    return {"status": "ready"}
