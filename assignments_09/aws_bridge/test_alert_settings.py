import boto3
import pytest
from moto import mock_aws

import alert_settings
from alert_settings import MissingSettingError, get_alert_settings, get_setting


@pytest.fixture
def ssm(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.delenv("GRADEBOOK_TOKEN", raising=False)
    monkeypatch.delenv("SUBMISSION_THRESHOLD", raising=False)
    with mock_aws():
        yield boto3.client("ssm", region_name="us-east-1")


def put_parameter(ssm, name, value, parameter_type="String"):
    ssm.put_parameter(
        Name=f"/ctd/submission-alert/{name}",
        Value=value,
        Type=parameter_type,
    )


def test_environment_value_takes_precedence(ssm, monkeypatch):
    put_parameter(ssm, "gradebook_token", "parameter-token")
    monkeypatch.setenv("GRADEBOOK_TOKEN", "environment-token")

    assert get_setting("gradebook_token", ssm) == "environment-token"


def test_reads_parameter_when_environment_is_missing(ssm):
    put_parameter(ssm, "submission_threshold", "80")

    assert get_setting("submission_threshold", ssm) == "80"


def test_secure_string_is_returned_decrypted(ssm):
    put_parameter(ssm, "gradebook_token", "plain-text-token", "SecureString")

    assert get_setting("gradebook_token", ssm) == "plain-text-token"


def test_empty_environment_value_is_ignored(ssm, monkeypatch):
    put_parameter(ssm, "gradebook_token", "parameter-token")
    monkeypatch.setenv("GRADEBOOK_TOKEN", "")

    assert get_setting("gradebook_token", ssm) == "parameter-token"


def test_missing_setting_raises_helpful_error(ssm):
    with pytest.raises(MissingSettingError, match="gradebook_token"):
        get_setting("gradebook_token", ssm)


def test_get_alert_settings_converts_threshold_to_float(ssm):
    put_parameter(ssm, "gradebook_token", "sample-token", "SecureString")
    put_parameter(ssm, "submission_threshold", "80")

    settings = get_alert_settings(ssm)

    assert settings == {"gradebook_token": "sample-token", "threshold": 80.0}
    assert isinstance(settings["gradebook_token"], str)
    assert isinstance(settings["threshold"], float)


def test_environment_path_does_not_create_aws_client(monkeypatch):
    def no_aws(*args, **kwargs):
        pytest.fail("get_setting created an AWS client despite an environment value")

    monkeypatch.setattr(alert_settings.boto3, "client", no_aws)
    monkeypatch.setenv("GRADEBOOK_TOKEN", "local-token")

    assert get_setting("gradebook_token") == "local-token"
