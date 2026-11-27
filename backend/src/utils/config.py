"""Application configuration and lazy-initialized AWS clients."""

import os
from functools import lru_cache
import boto3
from botocore.config import Config


class Settings:
    """Environment-backed runtime configuration."""

    @property
    def table_name(self) -> str:
        return os.environ.get("TABLE_NAME", "CampusConnect")

    @property
    def bucket_name(self) -> str:
        return os.environ.get("BUCKET_NAME", "")

    @property
    def cognito_user_pool_id(self) -> str:
        return os.environ.get("COGNITO_USER_POOL_ID", "")

    @property
    def aws_region(self) -> str:
        return os.environ.get("AWS_REGION", os.environ.get("AWS_DEFAULT_REGION", "ap-southeast-2"))

    @property
    def app_env(self) -> str:
        return os.environ.get("APP_ENV", "dev")

    @property
    def allowed_origin(self) -> str:
        return os.environ.get("ALLOWED_ORIGIN", "*")


settings = Settings()


@lru_cache(maxsize=1)
def get_dynamodb_resource():
    return boto3.resource("dynamodb", region_name=settings.aws_region)


@lru_cache(maxsize=1)
def get_dynamodb_client():
    return boto3.client("dynamodb", region_name=settings.aws_region)


def get_table():
    return get_dynamodb_resource().Table(settings.table_name)


@lru_cache(maxsize=1)
def get_s3_client():
    return boto3.client(
        "s3",
        region_name=settings.aws_region,
        endpoint_url=f"https://s3.{settings.aws_region}.amazonaws.com",
        config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}),
    )


@lru_cache(maxsize=1)
def get_cognito_client():
    return boto3.client("cognito-idp", region_name=settings.aws_region)
