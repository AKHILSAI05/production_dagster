"""S3 resource with bounded exponential-backoff retries."""
from collections.abc import Iterable
from dagster import ConfigurableResource
import boto3
from botocore.config import Config


class S3Resource(ConfigurableResource):
    region_name: str
    max_attempts: int = 5

    def client(self):
        return boto3.client("s3", region_name=self.region_name, config=Config(retries={"max_attempts": self.max_attempts, "mode": "standard"}))

    def list_objects(self, bucket: str, prefix: str = "") -> Iterable[dict]:
        paginator = self.client().get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
            yield from page.get("Contents", [])
