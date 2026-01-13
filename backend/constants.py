import os

DB_URL  = os.getenv("DATABASE_URL")
PUBLIC_S3_BASE = os.getenv('S3_ENDPOINT_URL')
PRIVATE_S3_BASE=os.getenv('S3_PUBLIC_BASE_URL')