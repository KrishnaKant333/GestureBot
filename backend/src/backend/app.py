from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="GestureBot API",
    description="Backend API for GestureBot",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins = ["http://localhost:3000"],
    # next js ka url
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {
        "message" : "GestureBot backend is running"
    }

@app.get("/health")
def health_check():
    return{
        "status" : "healthy"
    }