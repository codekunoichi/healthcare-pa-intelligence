from fastapi import FastAPI
from app.api.routes import router

app = FastAPI(title="Healthcare PA Intelligence System")

app.include_router(router)

@app.get("/")
async def root():
    return {"message": "Healthcare PA Intelligence System - Demo for RCM automation"}