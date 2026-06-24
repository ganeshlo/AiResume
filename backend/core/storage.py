"""Private S3 storage backend with KMS encryption + signed URLs."""
from __future__ import annotations

from storages.backends.s3boto3 import S3Boto3Storage


class SecurePrivateS3Storage(S3Boto3Storage):
    """
    All resume/profile files use this storage class.
    - default_acl=None → relies on bucket policy
    - querystring_auth=True → pre-signed URLs for download
    """
    default_acl = None
    file_overwrite = False
    querystring_auth = True
    object_parameters = {
        "ServerSideEncryption": "aws:kms",
        "CacheControl": "max-age=86400",
    }
