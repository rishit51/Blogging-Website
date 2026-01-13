from fastapi import APIRouter
import uuid
import boto3
from pydantic import BaseModel, Field
from constants import PRIVATE_S3_BASE
s3 = boto3.client(
    "s3",
    endpoint_url=PRIVATE_S3_BASE,
    aws_access_key_id="minioadmin",
    aws_secret_access_key="minioadmin",
    region_name="us-east-1"
)

BUCKET = "blog-media"


class PresignRequest(BaseModel):
    filename: str = Field(..., example="cover.png")
    content_type: str = Field(..., example="image/png")


bucket_router = APIRouter(
    prefix="/buckets",
    tags=["buckets"]
)


@bucket_router.post("/presign")
def presign_upload(req: PresignRequest):
    key = f"blog-images/temp/{uuid.uuid4()}-{req.filename}"

    upload_url = s3.generate_presigned_url(
        ClientMethod="put_object",
        Params={
            "Bucket": BUCKET,
            "Key": key,
            "ContentType": req.content_type,
        },
        ExpiresIn=300,
    )

    return {
        "upload_url": upload_url,
        "temp_key": key,
    }
