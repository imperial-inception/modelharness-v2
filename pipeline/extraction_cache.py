"""ModelHarness v2.1 — Content-Addressable SQLite WAL Extraction Cache (`MH-SYS-07`, `SA-4`).

Uses ONLY Python >= 3.12 standard library (`sqlite3`, `hashlib`, `json`, `threading`).
Keyed by `SHA-256(canonical_req_row || pack_sha256 || store1_2_digest || schema_version)`
so unchanged requirements resolve in ~0 ms while any pack, dictionary, baseline AST,
or requirement text edit automatically invalidates stale entries.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from core.schemas import IntentBundle, QualityScreeningResult

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CACHE_PATH = REPO_ROOT / ".cache" / "extractions.sqlite3"
EXTRACTOR_SCHEMA_VERSION = "2.1.0"


def compute_extraction_cache_key(
    screened: QualityScreeningResult,
    *,
    pack_id: str = "ears_incose_default",
    pack_sha256: str = "",
    store1_2_digest: str = "",
    schema_version: str = EXTRACTOR_SCHEMA_VERSION,
) -> str:
    """Compute composite SHA-256 cache key preventing stale hits across pack or context changes (`SA-4`)."""
    payload = {
        "schema_version": schema_version,
        "pack_id": pack_id,
        "pack_sha256": pack_sha256,
        "store1_2_digest": store1_2_digest,
        "req": {
            "req_id": screened.req_id,
            "parent_req_id": screened.parent_req_id or "",
            "raw_text": " ".join(screened.raw_text.strip().split()),
            "dal": screened.dal,
            "verification_method": screened.verification_method,
            "owner": screened.owner,
            "inferred_category": screened.inferred_category,
            "spec_level": screened.spec_level,
        },
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class ExtractionCache:
    """Thread-safe SQLite WAL content-addressable cache for Layer 1 `IntentBundle`s."""

    def __init__(self, db_path: str | Path = DEFAULT_CACHE_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.hits = 0
        self.misses = 0
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=5.0)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        return conn

    def _init_db(self) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS extraction_cache (
                        cache_key TEXT PRIMARY KEY,
                        req_id TEXT NOT NULL,
                        pack_id TEXT NOT NULL,
                        pack_sha256 TEXT NOT NULL,
                        model_name TEXT NOT NULL,
                        bundle_json TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );
                    """
                )
                conn.commit()
            finally:
                conn.close()

    def get(self, cache_key: str) -> IntentBundle | None:
        """Retrieve a cached `IntentBundle` if `cache_key` exists and validates cleanly."""
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT bundle_json FROM extraction_cache WHERE cache_key = ?",
                    (cache_key,),
                ).fetchone()
            finally:
                conn.close()

            if row is None:
                self.misses += 1
                return None

            try:
                bundle = IntentBundle.model_validate_json(row[0])
                self.hits += 1
                return bundle
            except Exception:
                self.misses += 1
                return None

    def put(
        self,
        cache_key: str,
        bundle: IntentBundle,
        *,
        pack_id: str = "ears_incose_default",
        pack_sha256: str = "",
        model_name: str = "",
    ) -> None:
        """Persist a frozen `IntentBundle` into the content-addressable SQLite WAL cache."""
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        bundle_json = bundle.model_dump_json()
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO extraction_cache
                    (cache_key, req_id, pack_id, pack_sha256, model_name, bundle_json, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (cache_key, bundle.req_id, pack_id, pack_sha256, model_name, bundle_json, ts),
                )
                conn.commit()
            finally:
                conn.close()

    def count(self) -> int:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute("SELECT COUNT(*) FROM extraction_cache").fetchone()
                return int(row[0]) if row else 0
            finally:
                conn.close()

    def stats(self) -> dict[str, int]:
        return {
            "hits": self.hits,
            "misses": self.misses,
            "stored_rows": self.count(),
        }
