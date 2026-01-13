from fastapi import FastAPI
from routes.auth import auth_service_roter
from routes.users import user_router
from routes.blogs import post_router
from routes.bucket import bucket_router
from routes.engagement import engagement_router
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware




origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    # add your frontend domains here
]


app = FastAPI()
app.include_router(auth_service_roter)
app.include_router(user_router)
app.include_router(post_router)
app.include_router(engagement_router)
app.include_router(bucket_router)
app.add_middleware(
    
    CORSMiddleware,
    allow_origins=origins,     
    allow_credentials=True,
    allow_methods=["*"],         
    allow_headers=["*"],          # Authorization, Content-Type, etc.
)
