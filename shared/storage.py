"""
S3-compatible storage client for MinIO/AWS S3.
Handles upload, download, and pre-signed URL generation for artifacts.
"""

import os
import io
from datetime import timedelta
from typing import Optional, BinaryIO
from minio import Minio
from minio.error import S3Error
import logging

logger = logging.getLogger(__name__)


class StorageClient:
    """S3-compatible storage client wrapper."""
    
    def __init__(
        self,
        endpoint: Optional[str] = None,
        access_key: Optional[str] = None,
        secret_key: Optional[str] = None,
        secure: bool = False,
        bucket_reports: str = "provax-reports",
        bucket_artifacts: str = "provax-artifacts"
    ):
        """
        Initialize storage client.
        
        Args:
            endpoint: MinIO/S3 endpoint (e.g., "localhost:9000")
            access_key: Access key ID
            secret_key: Secret access key
            secure: Use HTTPS
            bucket_reports: Bucket name for PDF reports
            bucket_artifacts: Bucket name for other artifacts
        """
        self.endpoint = endpoint or os.getenv("MINIO_ENDPOINT", "localhost:9000")
        self.access_key = access_key or os.getenv("MINIO_ACCESS_KEY", "minioadmin")
        self.secret_key = secret_key or os.getenv("MINIO_SECRET_KEY", "minioadmin")
        self.secure = secure or os.getenv("MINIO_USE_SSL", "false").lower() == "true"
        self.bucket_reports = bucket_reports
        self.bucket_artifacts = bucket_artifacts
        
        # Initialize MinIO client
        self.client = Minio(
            self.endpoint,
            access_key=self.access_key,
            secret_key=self.secret_key,
            secure=self.secure
        )
        
        # Ensure buckets exist
        self._ensure_buckets()
    
    def _ensure_buckets(self):
        """Create buckets if they don't exist."""
        for bucket in [self.bucket_reports, self.bucket_artifacts]:
            try:
                if not self.client.bucket_exists(bucket):
                    self.client.make_bucket(bucket)
                    logger.info(f"Created bucket: {bucket}")
                    
                    # Set public read policy for reports (for QR code access)
                    if bucket == self.bucket_reports:
                        policy = {
                            "Version": "2012-10-17",
                            "Statement": [
                                {
                                    "Effect": "Allow",
                                    "Principal": {"AWS": "*"},
                                    "Action": ["s3:GetObject"],
                                    "Resource": [f"arn:aws:s3:::{bucket}/*"]
                                }
                            ]
                        }
                        import json
                        self.client.set_bucket_policy(bucket, json.dumps(policy))
            except S3Error as e:
                logger.error(f"Error ensuring bucket {bucket}: {e}")
    
    def upload_file(
        self,
        file_path: str,
        object_name: str,
        bucket: Optional[str] = None,
        content_type: str = "application/octet-stream"
    ) -> str:
        """
        Upload a file to storage.
        
        Args:
            file_path: Local file path
            object_name: Object key in bucket
            bucket: Target bucket (default: artifacts)
            content_type: MIME type
            
        Returns:
            Object URL
        """
        bucket = bucket or self.bucket_artifacts
        
        try:
            self.client.fput_object(
                bucket,
                object_name,
                file_path,
                content_type=content_type
            )
            logger.info(f"Uploaded {file_path} to {bucket}/{object_name}")
            return self.get_url(object_name, bucket)
        except S3Error as e:
            logger.error(f"Upload failed: {e}")
            raise
    
    def upload_bytes(
        self,
        data: bytes,
        object_name: str,
        bucket: Optional[str] = None,
        content_type: str = "application/octet-stream"
    ) -> str:
        """
        Upload bytes to storage.
        
        Args:
            data: Bytes to upload
            object_name: Object key in bucket
            bucket: Target bucket
            content_type: MIME type
            
        Returns:
            Object URL
        """
        bucket = bucket or self.bucket_artifacts
        
        try:
            data_stream = io.BytesIO(data)
            self.client.put_object(
                bucket,
                object_name,
                data_stream,
                length=len(data),
                content_type=content_type
            )
            logger.info(f"Uploaded bytes to {bucket}/{object_name}")
            return self.get_url(object_name, bucket)
        except S3Error as e:
            logger.error(f"Upload failed: {e}")
            raise
    
    def download_file(
        self,
        object_name: str,
        file_path: str,
        bucket: Optional[str] = None
    ):
        """
        Download a file from storage.
        
        Args:
            object_name: Object key in bucket
            file_path: Local destination path
            bucket: Source bucket
        """
        bucket = bucket or self.bucket_artifacts
        
        try:
            self.client.fget_object(bucket, object_name, file_path)
            logger.info(f"Downloaded {bucket}/{object_name} to {file_path}")
        except S3Error as e:
            logger.error(f"Download failed: {e}")
            raise
    
    def get_presigned_url(
        self,
        object_name: str,
        bucket: Optional[str] = None,
        expires: timedelta = timedelta(days=7)
    ) -> str:
        """
        Generate a pre-signed URL for object access.
        
        Args:
            object_name: Object key
            bucket: Bucket name
            expires: URL expiration time
            
        Returns:
            Pre-signed URL
        """
        bucket = bucket or self.bucket_reports
        
        try:
            url = self.client.presigned_get_object(bucket, object_name, expires)
            return url
        except S3Error as e:
            logger.error(f"Failed to generate presigned URL: {e}")
            raise
    
    def get_url(self, object_name: str, bucket: Optional[str] = None) -> str:
        """
        Get public URL for an object (if bucket has public policy).
        
        Args:
            object_name: Object key
            bucket: Bucket name
            
        Returns:
            Public URL
        """
        bucket = bucket or self.bucket_artifacts
        protocol = "https" if self.secure else "http"
        return f"{protocol}://{self.endpoint}/{bucket}/{object_name}"
    
    def delete_object(self, object_name: str, bucket: Optional[str] = None):
        """
        Delete an object from storage.
        
        Args:
            object_name: Object key
            bucket: Bucket name
        """
        bucket = bucket or self.bucket_artifacts
        
        try:
            self.client.remove_object(bucket, object_name)
            logger.info(f"Deleted {bucket}/{object_name}")
        except S3Error as e:
            logger.error(f"Delete failed: {e}")
            raise
    
    def list_objects(self, prefix: str = "", bucket: Optional[str] = None):
        """
        List objects in bucket with given prefix.
        
        Args:
            prefix: Object key prefix
            bucket: Bucket name
            
        Returns:
            List of object names
        """
        bucket = bucket or self.bucket_artifacts
        
        try:
            objects = self.client.list_objects(bucket, prefix=prefix, recursive=True)
            return [obj.object_name for obj in objects]
        except S3Error as e:
            logger.error(f"List failed: {e}")
            raise


# Singleton instance
_storage_client: Optional[StorageClient] = None


def get_storage_client() -> StorageClient:
    """Get or create singleton storage client."""
    global _storage_client
    if _storage_client is None:
        _storage_client = StorageClient()
    return _storage_client
