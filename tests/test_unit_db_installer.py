import hashlib
import json
from pathlib import Path
import pytest

from phantom.workflow.scripts.db_installer import (
    DEFAULT_DB_BASE_URL,
    DEFAULT_DB_VERSION,
    build_bundle_urls,
    get_major_version_prefix,
    install_databases,
    normalize_version,
    parse_sha256_file,
    verify_sha256,
)


def test_version_and_url_construction():
    assert normalize_version("1.0.0") == "v1.0.0"
    assert normalize_version("v1.0.0") == "v1.0.0"
    assert get_major_version_prefix("v1.0.0") == "v1"
    assert get_major_version_prefix("2.3.4") == "v2"

    archive_url, checksum_url = build_bundle_urls(
        db_base_url=f"{DEFAULT_DB_BASE_URL}/",
        db_version=DEFAULT_DB_VERSION,
    )
    assert archive_url == "https://db.kutzen.org/phantom/v1/phantom-db-v1.0.0.tar.zst"
    assert checksum_url == "https://db.kutzen.org/phantom/v1/phantom-db-v1.0.0.tar.zst.sha256"

    with pytest.raises(ValueError):
        normalize_version("invalid")


def test_checksum_verification_pass_and_fail(tmp_path):
    payload = b"phantom-db-test-payload"
    expected = hashlib.sha256(payload).hexdigest()

    archive = tmp_path / "phantom-db-v1.0.0.tar.zst"
    archive.write_bytes(payload)

    sha_file = tmp_path / "phantom-db-v1.0.0.tar.zst.sha256"
    sha_file.write_text(f"{expected}  phantom-db-v1.0.0.tar.zst\n", encoding="utf-8")

    assert parse_sha256_file(sha_file) == expected
    verify_sha256(archive, expected)

    with pytest.raises(ValueError, match="SHA-256 checksum mismatch"):
        verify_sha256(archive, "0" * 64)


def test_install_databases_success_with_top_level_stripping(tmp_path, monkeypatch):
    archive_bytes = b"mock-zst-archive-bytes"
    expected_sha = hashlib.sha256(archive_bytes).hexdigest()

    def fake_download(url: str, dest: Path, **_kwargs) -> Path:
        dest.parent.mkdir(parents=True, exist_ok=True)
        if url.endswith(".sha256"):
            dest.write_text(f"{expected_sha}  phantom-db-v1.0.0.tar.zst\n", encoding="utf-8")
        else:
            dest.write_bytes(archive_bytes)
        return dest

    def fake_extract(_archive: Path, extract_dir: Path) -> None:
        # Simulate archive containing a single top-level wrapper directory
        root = extract_dir / "phantom-db-v1.0.0"
        for tool in ("pharokka", "phold", "phynteny"):
            (root / tool).mkdir(parents=True, exist_ok=True)
            (root / tool / "marker.txt").write_text(tool, encoding="utf-8")
        (root / "manifest.json").write_text(json.dumps({"version": "v1.0.0"}), encoding="utf-8")

    monkeypatch.setattr("phantom.workflow.scripts.db_installer._download_with_resume", fake_download)
    monkeypatch.setattr("phantom.workflow.scripts.db_installer._extract_tar_zst", fake_extract)

    db_dir = tmp_path / "databases"
    installed = install_databases(db_dir=db_dir, db_version="v1.0.0", quiet=True)

    assert installed == (db_dir / "v1.0.0").resolve()
    assert (installed / "pharokka" / "marker.txt").exists()
    assert (installed / "phold" / "marker.txt").exists()
    assert (installed / "phynteny" / "marker.txt").exists()
    assert (installed / "manifest.json").exists()
    # Staging directory must be cleaned up
    assert not list(db_dir.glob(".staging_*"))


def test_install_databases_checksum_mismatch_cleans_staging(tmp_path, monkeypatch):
    def fake_download(url: str, dest: Path, **_kwargs) -> Path:
        dest.parent.mkdir(parents=True, exist_ok=True)
        if url.endswith(".sha256"):
            dest.write_text(f"{'a' * 64}  phantom-db-v1.0.0.tar.zst\n", encoding="utf-8")
        else:
            dest.write_bytes(b"corrupted-bytes")
        return dest

    monkeypatch.setattr("phantom.workflow.scripts.db_installer._download_with_resume", fake_download)

    db_dir = tmp_path / "databases"
    with pytest.raises(ValueError, match="SHA-256 checksum mismatch"):
        install_databases(db_dir=db_dir, db_version="v1.0.0", quiet=True)

    assert not (db_dir / "v1.0.0").exists()
    assert not list(db_dir.glob(".staging_*"))


def test_install_databases_validation_failure_preserves_existing_and_cleans_staging(tmp_path, monkeypatch):
    db_dir = tmp_path / "databases"
    existing = db_dir / "v1.0.0"
    for tool in ("pharokka", "phold", "phynteny"):
        (existing / tool).mkdir(parents=True, exist_ok=True)
        (existing / tool / "existing.txt").write_text("keep", encoding="utf-8")

    archive_bytes = b"incomplete-bundle"
    expected_sha = hashlib.sha256(archive_bytes).hexdigest()

    def fake_download(url: str, dest: Path, **_kwargs) -> Path:
        dest.parent.mkdir(parents=True, exist_ok=True)
        if url.endswith(".sha256"):
            dest.write_text(f"{expected_sha}  phantom-db-v1.0.0.tar.zst\n", encoding="utf-8")
        else:
            dest.write_bytes(archive_bytes)
        return dest

    def fake_extract(_archive: Path, extract_dir: Path) -> None:
        # Missing phynteny/
        for tool in ("pharokka", "phold"):
            (extract_dir / tool).mkdir(parents=True, exist_ok=True)
            (extract_dir / tool / "marker.txt").write_text(tool, encoding="utf-8")

    monkeypatch.setattr("phantom.workflow.scripts.db_installer._download_with_resume", fake_download)
    monkeypatch.setattr("phantom.workflow.scripts.db_installer._extract_tar_zst", fake_extract)

    with pytest.raises(ValueError, match="Missing required database directory 'phynteny'"):
        install_databases(db_dir=db_dir, db_version="v1.0.0", force=True, quiet=True)

    assert (existing / "phynteny" / "existing.txt").exists()
    assert not list(db_dir.glob(".staging_*"))
