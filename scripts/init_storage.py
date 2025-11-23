"""
Initialize MinIO storage buckets and policies.
"""

import os
import sys
from minio import Minio
from minio.error import S3Error
import json

def main():
    print("Initializing PROVAX storage...")
    
    # Get MinIO credentials
    endpoint = os.getenv('MINIO_ENDPOINT', 'localhost:9000')
    access_key = os.getenv('MINIO_ACCESS_KEY', 'minioadmin')
    secret_key = os.getenv('MINIO_SECRET_KEY', 'minioadmin')
    
    # Create client
    client = Minio(
        endpoint,
        access_key=access_key,
        secret_key=secret_key,
        secure=False
    )
    
    # Define buckets
    buckets = [
        'provax-reports',
        'provax-artifacts',
        'provax-models'
    ]
    
    # Create buckets
    for bucket in buckets:
        try:
            if not client.bucket_exists(bucket):
                client.make_bucket(bucket)
                print(f"✓ Created bucket: {bucket}")
            else:
                print(f"✓ Bucket already exists: {bucket}")
            
            # Set public read policy for reports and artifacts buckets
            if bucket in ['provax-reports', 'provax-artifacts']:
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
                client.set_bucket_policy(bucket, json.dumps(policy))
                print(f"  → Set public read policy for {bucket}")
                
        except S3Error as e:
            print(f"✗ Error with bucket {bucket}: {e}")
            return 1
    
    print("\n✓ Storage initialization complete!")
    print(f"\nMinIO Console: http://{endpoint.replace(':9000', ':9001')}")
    print(f"Access Key: {access_key}")
    print(f"Secret Key: {secret_key}")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
