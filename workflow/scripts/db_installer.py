"""
Atomic, checksum-verified database provisioning for PHANTOM.

Downloads pre-built `.tar.zst` database bundles from the configured R2 mirror,
verifies SHA-256 checksums in a staging directory, extracts with top-level
directory stripping, validates expected tool directories, and atomically swaps
into `<db_dir>/<db_version>/`.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import tarfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Iterable, Optional, Tuple


DEFAULT_DB_BASE_URL = "https://db.kutzen.org/phantom"
DEFAULT_DB_VERSION = "v1.0.0"
DEFAULT_DB_DIR = "workflow/databases"
REQUIRED_TOOL_DIRS = ("pharokka", "phold", "phynteny")
_SEMVER_RE = re.compile(r"^v?(\d+)\.\d+\.\d+(?:[-+].+)?$")


def normalize_version(db_version: str) -> str:
    """Normalize a semantic version string to always include a leading 'v'."""
    ver = db_version.strip()
    if not ver:
        raise ValueError("db_version must not be empty")
    if not ver.startswith("v"):
        ver = f"v{ver}"
    if not _SEMVER_RE.match(ver):
        raise ValueError(
            f"Invalid db_version '{db_version}'. Expected semantic version like 'v1.0.0'."
        )
    return ver


def get_major_version_prefix(db_version: str) -> str:
    """Derive the major-version URL prefix (e.g. 'v1' from 'v1.0.0')."""
    ver = normalize_version(db_version)
    match = _SEMVER_RE.match(ver)
    assert match is not None
    return f"v{match.group(1)}"


def build_bundle_urls(
    db_base_url: str = DEFAULT_DB_BASE_URL,
    db_version: str = DEFAULT_DB_VERSION,
) -> Tuple[str, str]:
    """
    Construct the `.tar.zst` archive URL and `.sha256` checksum URL from
    `db_base_url` and `db_version`.
    """
    base = db_base_url.strip().rstrip("/")
    if not base:
        raise ValueError("db_base_url must not be empty")
    ver = normalize_version(db_version)
    major = get_major_version_prefix(ver)
    archive_name = f"phantom-db-{ver}.tar.zst"
    archive_url = f"{base}/{major}/{archive_name}"
    checksum_url = f"{archive_url}.sha256"
    return archive_url, checksum_url


def _download_with_resume(
    url: str,
    dest: Path,
    *,
    retries: int = 3,
    retry_delay: float = 2.0,
    timeout: int = 60,
    chunk_size: int = 1024 * 1024,
) -> Path:
    """
    Download `url` to `dest` with retry and HTTP Range resume support.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    last_err: Optional[Exception] = None

    for attempt in range(1, retries + 1):
        try:
            existing_size = dest.stat().st_size if dest.exists() else 0
            headers = {"User-Agent": "phantom-db-installer/1.0"}
            if existing_size > 0:
                headers["Range"] = f"bytes={existing_size}-"

            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status = getattr(resp, "status", 200)
                if status == 416:
                    return dest
                if existing_size > 0 and status == 206:
                    mode = "ab"
                else:
                    mode = "wb"
                    existing_size = 0

                with open(dest, mode) as fh:
                    while True:
                        chunk = resp.read(chunk_size)
                        if not chunk:
                            break
                        fh.write(chunk)
            return dest
        except urllib.error.HTTPError as exc:
            if exc.code == 416 and dest.exists():
                return dest
            last_err = exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_err = exc

        if attempt < retries:
            time.sleep(retry_delay * attempt)

    raise RuntimeError(f"Failed to download {url} after {retries} attempts: {last_err}")


def parse_sha256_file(checksum_path: Path) -> str:
    """Parse a standard `<hex_digest>  <filename>` or `<hex_digest>` `.sha256` file."""
    content = checksum_path.read_text(encoding="utf-8").strip()
    if not content:
        raise ValueError(f"Checksum file is empty: {checksum_path}")
    digest = content.split()[0].lower()
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError(f"Invalid SHA-256 digest in {checksum_path}: '{digest}'")
    return digest


def compute_sha256(file_path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute the hexadecimal SHA-256 digest of `file_path`."""
    h = hashlib.sha256()
    with open(file_path, "rb") as fh:
        while True:
            chunk = fh.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest().lower()


def verify_sha256(archive_path: Path, expected_digest: str) -> None:
    """Verify `archive_path` against `expected_digest`, raising ValueError on mismatch."""
    actual = compute_sha256(archive_path)
    expected = expected_digest.strip().lower()
    if actual != expected:
        raise ValueError(
            f"SHA-256 checksum mismatch for {archive_path.name}: "
            f"expected {expected}, got {actual}"
        )


def _extract_tar_zst(archive_path: Path, extract_dir: Path) -> None:
    """
    Extract a `.tar.zst` archive into `extract_dir` using `zstandard` (if
    installed) or system `tar`/`zstd` CLI tools.
    """
    extract_dir.mkdir(parents=True, exist_ok=True)

    # Prefer Python zstandard if available (safe, no external binary dependency)
    try:
        import zstandard as zstd  # type: ignore

        dctx = zstd.ZstdDecompressor()
        with open(archive_path, "rb") as fh:
            with dctx.stream_reader(fh) as reader:
                with tarfile.open(fileobj=reader, mode="r|*") as tf:
                    _safe_extract_tar(tf, extract_dir)
        return
    except ImportError:
        pass

    # Fallback to system `zstd` + `tar` or `tar --zstd`
    if shutil.which("zstd") and shutil.which("tar"):
        zstd_proc = subprocess.Popen(
            ["zstd", "-dc", str(archive_path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            tar_proc = subprocess.run(
                ["tar", "-xf", "-", "-C", str(extract_dir)],
                stdin=zstd_proc.stdout,
                capture_output=True,
                check=False,
            )
            if zstd_proc.stdout is not None:
                zstd_proc.stdout.close()
            zstd_stderr = zstd_proc.stderr.read().decode("utf-8", errors="replace") if zstd_proc.stderr else ""
            zstd_rc = zstd_proc.wait()
            if zstd_rc != 0 or tar_proc.returncode != 0:
                raise RuntimeError(
                    f"Failed to extract {archive_path.name}: "
                    f"zstd({zstd_rc})={zstd_stderr.strip()} "
                    f"tar({tar_proc.returncode})={tar_proc.stderr.decode('utf-8', errors='replace').strip()}"
                )
        finally:
            if zstd_proc.poll() is None:
                zstd_proc.kill()
        return

    if shutil.which("tar"):
        res = subprocess.run(
            ["tar", "--zstd", "-xf", str(archive_path), "-C", str(extract_dir)],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0:
            return
        raise RuntimeError(
            f"Failed to extract {archive_path.name} with 'tar --zstd': {res.stderr.strip()}"
        )

    raise RuntimeError(
        "Cannot extract .tar.zst archive: neither Python 'zstandard' nor 'zstd'/'tar' CLI is available."
    )


def _safe_extract_tar(tf: tarfile.TarFile, dest: Path) -> None:
    """Safely extract tar members preventing path traversal."""
    dest_resolved = dest.resolve()
    for member in tf:
        target = (dest_resolved / member.name).resolve()
        if target != dest_resolved and dest_resolved not in target.parents:
            raise ValueError(f"Unsafe path in archive: {member.name}")
        tf.extract(member, path=dest_resolved, set_attrs=True)


def _normalize_extracted_root(
    extract_dir: Path,
    target_dir: Path,
    required_dirs: Iterable[str] = REQUIRED_TOOL_DIRS,
) -> None:
    """
    Move extracted contents into `target_dir`, stripping a single top-level
    wrapper directory if present (e.g., `phantom-db-v1.0.0/pharokka/` ->
    `<target_dir>/pharokka/`).
    """
    req = set(required_dirs)
    top_entries = list(extract_dir.iterdir())
    top_names = {p.name for p in top_entries}

    if req.issubset(top_names):
        source_root = extract_dir
    elif len(top_entries) == 1 and top_entries[0].is_dir():
        source_root = top_entries[0]
    else:
        # Check if any single directory contains the required tool dirs
        matching_dirs = [
            p for p in top_entries
            if p.is_dir() and req.issubset({c.name for c in p.iterdir()})
        ]
        if len(matching_dirs) == 1:
            source_root = matching_dirs[0]
        else:
            source_root = extract_dir

    target_dir.mkdir(parents=True, exist_ok=True)
    for item in list(source_root.iterdir()):
        shutil.move(str(item), str(target_dir / item.name))


def validate_database_dir(
    db_root: Path,
    required_dirs: Iterable[str] = REQUIRED_TOOL_DIRS,
) -> None:
    """
    Validate that all required tool subdirectories exist and are non-empty.
    Raises ValueError on validation failure.
    """
    for tool_dir_name in required_dirs:
        tool_dir = db_root / tool_dir_name
        if not tool_dir.is_dir():
            raise ValueError(
                f"Missing required database directory '{tool_dir_name}' in {db_root}"
            )
        if not any(tool_dir.iterdir()):
            raise ValueError(
                f"Database directory '{tool_dir_name}' is empty in {db_root}"
            )


def install_databases(
    db_dir: str | Path = DEFAULT_DB_DIR,
    db_version: str = DEFAULT_DB_VERSION,
    db_base_url: str = DEFAULT_DB_BASE_URL,
    *,
    force: bool = False,
    retries: int = 3,
    quiet: bool = False,
) -> Path:
    """
    Download, verify, extract, validate, and atomically install the PHANTOM
    reference database bundle into `<db_dir>/<db_version>/`.

    Returns the resolved path to `<db_dir>/<db_version>/`.
    """
    ver = normalize_version(db_version)
    base_path = Path(db_dir).resolve()
    base_path.mkdir(parents=True, exist_ok=True)
    final_dir = base_path / ver

    if final_dir.exists():
        if not force:
            validate_database_dir(final_dir)
            if not quiet:
                print(f"[Phantom] Database {ver} already installed at {final_dir}")
            return final_dir

    archive_url, checksum_url = build_bundle_urls(db_base_url, ver)
    staging_dir = base_path / f".staging_{ver}_{os.getpid()}"
    if staging_dir.exists():
        shutil.rmtree(staging_dir, ignore_errors=True)
    staging_dir.mkdir(parents=True, exist_ok=True)

    archive_path = staging_dir / f"phantom-db-{ver}.tar.zst"
    checksum_path = staging_dir / f"phantom-db-{ver}.tar.zst.sha256"
    extract_dir = staging_dir / "extracted"
    assembled_dir = staging_dir / "assembled"

    backup_dir: Optional[Path] = None
    try:
        if not quiet:
            print(f"[Phantom] Downloading checksum from {checksum_url}...")
        _download_with_resume(checksum_url, checksum_path, retries=retries)
        expected_digest = parse_sha256_file(checksum_path)

        if not quiet:
            print(f"[Phantom] Downloading database bundle from {archive_url}...")
        _download_with_resume(archive_url, archive_path, retries=retries)

        if not quiet:
            print("[Phantom] Verifying SHA-256 checksum...")
        verify_sha256(archive_path, expected_digest)

        if not quiet:
            print("[Phantom] Extracting database archive...")
        _extract_tar_zst(archive_path, extract_dir)
        _normalize_extracted_root(extract_dir, assembled_dir)

        if not quiet:
            print("[Phantom] Validating extracted database structure...")
        validate_database_dir(assembled_dir)

        # Atomic swap into final_dir
        if final_dir.exists():
            backup_dir = base_path / f".backup_{ver}_{os.getpid()}"
            if backup_dir.exists():
                shutil.rmtree(backup_dir)
            os.replace(final_dir, backup_dir)

        os.replace(assembled_dir, final_dir)

        if backup_dir is not None and backup_dir.exists():
            shutil.rmtree(backup_dir, ignore_errors=True)

        if not quiet:
            print(f"[Phantom] Database {ver} installed successfully at {final_dir}")
        return final_dir
    except Exception:
        # Roll back backup if atomic swap failed mid-way
        if backup_dir is not None and backup_dir.exists() and not final_dir.exists():
            try:
                os.replace(backup_dir, final_dir)
            except OSError:
                pass
        raise
    finally:
        if staging_dir.exists():
            shutil.rmtree(staging_dir, ignore_errors=True)
