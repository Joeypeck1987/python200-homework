"""Load submission-alert settings from the environment or AWS Parameter Store."""

import os

import boto3


PARAMETER_PREFIX = "/ctd/submission-alert/"


class MissingSettingError(Exception):
    """Raised when an alert setting is missing from both supported sources."""


def get_setting(name, ssm_client=None):
    """Return one setting as a string, preferring a non-empty env var."""
    env_name = name.upper()
    env_value = os.getenv(env_name)
    if env_value:
        return env_value

    parameter_name = PARAMETER_PREFIX + name
    if ssm_client is None:
        ssm_client = boto3.client("ssm", region_name="us-east-1")

    try:
        response = ssm_client.get_parameter(
            Name=parameter_name,
            WithDecryption=True,
        )
    except ssm_client.exceptions.ParameterNotFound as exc:
        raise MissingSettingError(
            f"Missing setting '{name}'. Set environment variable {env_name} "
            f"or create Parameter Store parameter {parameter_name}."
        ) from exc

    return response["Parameter"]["Value"]


def get_alert_settings(ssm_client=None):
    """Return both alert settings in their expected types."""
    return {
        "gradebook_token": get_setting("gradebook_token", ssm_client),
        "threshold": float(get_setting("submission_threshold", ssm_client)),
    }
