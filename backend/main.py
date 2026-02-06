from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import models
from database import engine
from routes import items

# Create database tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="FastAPI + React Integration")

# CORS Configuration
origins = [
    "http://localhost:3000",
    "http://localhost:5173",  # Common Vite port
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(items.router)
from routes import auth
app.include_router(auth.router)

@app.get("/")
def read_root():
    return {"message": "Welcome to FastAPI Backend"}
