# Source / AI Citation
# Description: AWS S3 utility functions for file upload, download, and management.
# Source:
# AI Use: Generated with Gemini CLI on 2025-11-02.
#   Prompt: "Write Python utility functions for uploading and downloading files to AWS S3 using boto3, with error handling."
# Notes: Modified to use configuration from settings
import boto3
import uuid
from django.conf import settings
from botocore.exceptions import ClientError


def get_s3_client():
    """Initializes and returns a boto3 S3 client."""
    return boto3.client(
        "s3",
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        region_name=settings.AWS_S3_REGION_NAME,
    )


def upload_file_to_s3(file_obj, folder):
    """
    Uploads a file object to a specified folder in S3 and returns the key.
    """
    s3_client = get_s3_client()
    file_extension = file_obj.name.split(".")[-1]
    key = f"{settings.ENVIRONMENT_PATH}/{folder}/{uuid.uuid4()}.{file_extension}"

    try:
        s3_client.upload_fileobj(file_obj, settings.AWS_STORAGE_BUCKET_NAME, key)
        return key
    except ClientError as e:
        print(f"Error uploading to S3: {e}")
        return None


def generate_presigned_url(key, expiration=3600):
    """
    Generate a presigned URL to share an S3 object for a limited time. Expiration is in seconds.
    """
    if not key:
        return None

    s3_client = get_s3_client()
    try:
        response = s3_client.generate_presigned_url(
            "get_object",
            Params={"Bucket": settings.AWS_STORAGE_BUCKET_NAME, "Key": key},
            ExpiresIn=expiration,  # URL expires in 1 hour
        )
        return response
    except ClientError as e:
        print(f"Error generating presigned URL: {e}")
        return None


def delete_file_from_s3(key):
    """Deletes a file from S3 given its key."""
    if not key:
        return

    s3_client = get_s3_client()
    try:
        s3_client.delete_object(Bucket=settings.AWS_STORAGE_BUCKET_NAME, Key=key)
    except ClientError as e:
        print(f"Error deleting file from S3: {e}")
