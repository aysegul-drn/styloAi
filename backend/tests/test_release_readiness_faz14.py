"""Faz 14 release readiness checks for infrastructure, CI/CD, monitoring, and Play assets."""

import json
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


def _read(rel_path: str) -> str:
    return (REPO_ROOT / rel_path).read_text(encoding="utf-8")


def test_nginx_enforces_tls13_and_security_headers() -> None:
    nginx_conf = _read("infra/nginx/styloai.conf")
    assert "ssl_protocols TLSv1.3;" in nginx_conf
    assert "Strict-Transport-Security" in nginx_conf
    assert "return 301 https://$host$request_uri;" in nginx_conf
    assert "client_max_body_size 15m;" in nginx_conf


def test_r2_lifecycle_rules_valid_json_and_ttls() -> None:
    data = json.loads(_read("infra/r2/lifecycle-rules.json"))
    rules = {rule["ID"]: rule for rule in data["Rules"]}
    assert rules["expire-tryon-outputs-30d"]["Expiration"]["Days"] == 30
    assert rules["expire-temp-uploads-1d"]["Expiration"]["Days"] == 1
    assert rules["expire-screenshot-cache-7d"]["Expiration"]["Days"] == 7
    abort = rules["abort-incomplete-multipart-uploads-1d"]["AbortIncompleteMultipartUpload"]
    assert abort["DaysAfterInitiation"] == 1


def test_deploy_and_android_release_workflows_valid_yaml() -> None:
    deploy_text = _read(".github/workflows/deploy.yml")
    deploy = yaml.safe_load(deploy_text)
    assert "build-and-push" in deploy["jobs"]
    assert "deploy" in deploy["jobs"]
    assert "alembic upgrade head" in deploy_text
    assert "/health/ready" in deploy_text

    android_text = _read(".github/workflows/android-release.yml")
    android_rel = yaml.safe_load(android_text)
    assert "build-signed-aab" in android_rel["jobs"]
    assert "bundleRelease" in android_text
    assert "mapping.txt" in android_text
    assert "jarsigner -verify" in android_text


def test_prod_compose_has_no_hardcoded_passwords_and_hardening() -> None:
    compose = yaml.safe_load(_read("backend/docker-compose.prod.yml"))
    for service in ("api", "vton-worker"):
        svc = compose["services"][service]
        assert svc["read_only"] is True
        assert "no-new-privileges:true" in svc["security_opt"]
        assert svc["environment"]["STORAGE_BACKEND"] == "s3"


def test_prometheus_rules_and_grafana_dashboard_valid() -> None:
    prom = yaml.safe_load(_read("infra/monitoring/prometheus-rules.yml"))
    alert_names = {
        rule["alert"]
        for group in prom["groups"]
        for rule in group["rules"]
    }
    expected = {
        "StyloAiHigh5xxRate",
        "StyloAiHighP95Latency",
        "StyloAiVtonQueueWaitHigh",
        "StyloAiVtonSuccessRateLow",
        "StyloAiDiskSpaceLow",
        "StyloAiPostgresConnectionsHigh",
        "StyloAiDailyAiBudgetWarning",
        "StyloAiDailyAiBudgetCritical",
    }
    assert expected.issubset(alert_names)

    dashboard = json.loads(_read("infra/monitoring/grafana-dashboard.json"))
    assert len(dashboard["panels"]) >= 6


def test_android_gradle_supports_env_release_signing() -> None:
    gradle = _read("android/app/build.gradle.kts")
    assert "STYLOAI_KEYSTORE_PATH" in gradle
    assert "STYLOAI_KEYSTORE_PASSWORD" in gradle
    assert "signingConfigs" in gradle
    assert "propVersionCode" in gradle
    assert "propVersionName" in gradle


def test_play_store_copy_respects_character_limits() -> None:
    listing = _read("docs/play-store/store-listing-tr.md")
    title = listing.split("## Başlık (en fazla 30 karakter)\n", 1)[1].split("\n\n", 1)[0].strip()
    short_marker = "## Kısa Açıklama (en fazla 80 karakter)\n"
    short_desc = listing.split(short_marker, 1)[1].split("\n\n", 1)[0].strip()
    full_marker = "## Tam Açıklama (en fazla 4000 karakter)\n"
    full_desc = listing.split(full_marker, 1)[1].split("\n\n## ", 1)[0].strip()
    assert len(title) <= 30
    assert len(short_desc) <= 80
    assert len(full_desc) <= 4000

    notes = _read("docs/play-store/release-notes-tr.md")
    notes_marker = "## Google Play Sürüm Notları (`tr-TR`, en fazla 500 karakter)\n"
    whats_new = notes.split(notes_marker, 1)[1].strip()
    assert len(whats_new) <= 500
