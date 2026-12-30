from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from oms.core.config import assert_writable_path


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def compute_stage_hash(payload: Any) -> str:
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS episodes (
    episode_id TEXT PRIMARY KEY,
    topic_key TEXT NOT NULL,
    title TEXT NOT NULL,
    mode TEXT NOT NULL DEFAULT 'autopilot',
    domain_profile TEXT NOT NULL DEFAULT 'tech_ai',
    workspace_dir TEXT NOT NULL,
    source_refs_json TEXT NOT NULL DEFAULT '[]',
    human_stance TEXT NOT NULL DEFAULT '',
    current_stage TEXT NOT NULL DEFAULT 'INGESTED',
    stage_hashes_json TEXT NOT NULL DEFAULT '{}',
    linter_score REAL DEFAULT NULL,
    human_edit_ratio REAL DEFAULT NULL,
    qa_status TEXT NOT NULL DEFAULT 'PENDING',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS expression_memory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    episode_id TEXT NOT NULL,
    domain_profile TEXT NOT NULL DEFAULT 'tech_ai',
    hook_pattern TEXT NOT NULL DEFAULT '',
    metaphors_json TEXT NOT NULL DEFAULT '[]',
    closing_pattern TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (episode_id) REFERENCES episodes(episode_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS publish_telemetry (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    episode_id TEXT NOT NULL,
    platform TEXT NOT NULL,
    video_fingerprint TEXT NOT NULL,
    scheduled_at TEXT DEFAULT NULL,
    publish_mode TEXT NOT NULL DEFAULT 'DRAFT_ONLY',
    remote_object_id TEXT DEFAULT NULL,
    metrics_t1_json TEXT NOT NULL DEFAULT '{}',
    metrics_t3_json TEXT NOT NULL DEFAULT '{}',
    metrics_t7_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(episode_id, platform)
);

CREATE TABLE IF NOT EXISTS script_edit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    episode_id TEXT NOT NULL,
    module_index INTEGER NOT NULL,
    before_text TEXT NOT NULL,
    after_text TEXT NOT NULL,
    diff_unified TEXT NOT NULL,
    edit_ratio REAL NOT NULL DEFAULT 0.0,
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (episode_id) REFERENCES episodes(episode_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_publish_fp ON publish_telemetry(video_fingerprint, platform);
"""


class StudioDB:
    def __init__(self, db_path: Path, data_root: Path | None = None) -> None:
        self.db_path = assert_writable_path(db_path, data_root)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._conn() as conn:
            conn.executescript(SCHEMA_SQL)

    def upsert_episode(
        self,
        *,
        episode_id: str,
        topic_key: str,
        title: str,
        workspace_dir: Path,
        mode: str = "autopilot",
        domain_profile: str = "tech_ai",
        source_refs: list[str] | None = None,
        human_stance: str = "",
    ) -> dict[str, Any]:
        now = utc_now_iso()
        refs_json = json.dumps(source_refs or [], ensure_ascii=False)
        with self._conn() as conn:
            existing = conn.execute(
                "SELECT * FROM episodes WHERE episode_id = ?", (episode_id,)
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE episodes
                    SET topic_key=?, title=?, mode=?, domain_profile=?, workspace_dir=?,
                        source_refs_json=?, human_stance=?, updated_at=?
                    WHERE episode_id=?
                    """,
                    (
                        topic_key,
                        title,
                        mode,
                        domain_profile,
                        str(workspace_dir),
                        refs_json,
                        human_stance or existing["human_stance"],
                        now,
                        episode_id,
                    ),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO episodes (
                        episode_id, topic_key, title, mode, domain_profile, workspace_dir,
                        source_refs_json, human_stance, current_stage, stage_hashes_json,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'INGESTED', '{}', ?, ?)
                    """,
                    (
                        episode_id,
                        topic_key,
                        title,
                        mode,
                        domain_profile,
                        str(workspace_dir),
                        refs_json,
                        human_stance,
                        now,
                        now,
                    ),
                )
        return self.get_episode(episode_id)  # type: ignore[return-value]

    def get_episode(self, episode_id: str) -> dict[str, Any] | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM episodes WHERE episode_id = ?", (episode_id,)
            ).fetchone()
            return dict(row) if row else None

    def list_episodes(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM episodes ORDER BY updated_at DESC LIMIT ?", (limit,)
            ).fetchall()
            return [dict(r) for r in rows]

    def update_gate1_stance(
        self,
        *,
        episode_id: str,
        title: str,
        domain_profile: str,
        human_stance: str,
        approve: bool = True,
    ) -> dict[str, Any]:
        ep = self.get_episode(episode_id)
        if not ep:
            raise KeyError(f"Episode not found: {episode_id}")
        hashes = json.loads(ep["stage_hashes_json"] or "{}")
        hashes["GATE1"] = compute_stage_hash(
            {"title": title, "domain_profile": domain_profile, "human_stance": human_stance}
        )
        new_stage = "GATE1_APPROVED" if approve else ep["current_stage"]
        now = utc_now_iso()
        with self._conn() as conn:
            conn.execute(
                """
                UPDATE episodes
                SET title=?, domain_profile=?, human_stance=?, current_stage=?,
                    stage_hashes_json=?, updated_at=?
                WHERE episode_id=?
                """,
                (title, domain_profile, human_stance, new_stage, json.dumps(hashes), now, episode_id),
            )
        return self.get_episode(episode_id)  # type: ignore[return-value]

    def record_stage_completion(
        self,
        episode_id: str,
        stage_name: str,
        stage_hash: str,
        *,
        linter_score: float | None = None,
        human_edit_ratio: float | None = None,
        qa_status: str | None = None,
    ) -> None:
        ep = self.get_episode(episode_id)
        if not ep:
            raise KeyError(f"Episode not found: {episode_id}")
        hashes = json.loads(ep["stage_hashes_json"] or "{}")
        hashes[stage_name] = stage_hash
        now = utc_now_iso()
        with self._conn() as conn:
            conn.execute(
                """
                UPDATE episodes
                SET current_stage=?, stage_hashes_json=?,
                    linter_score=COALESCE(?, linter_score),
                    human_edit_ratio=COALESCE(?, human_edit_ratio),
                    qa_status=COALESCE(?, qa_status),
                    updated_at=?
                WHERE episode_id=?
                """,
                (
                    stage_name,
                    json.dumps(hashes, ensure_ascii=False),
                    linter_score,
                    human_edit_ratio,
                    qa_status,
                    now,
                    episode_id,
                ),
            )

    def should_skip_stage(self, episode_id: str, stage_name: str, stage_hash: str) -> bool:
        ep = self.get_episode(episode_id)
        if not ep:
            return False
        hashes = json.loads(ep["stage_hashes_json"] or "{}")
        return hashes.get(stage_name) == stage_hash

    def add_expression_memory(
        self,
        *,
        episode_id: str,
        domain_profile: str,
        hook_pattern: str,
        metaphors: list[str],
        closing_pattern: str,
    ) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO expression_memory (
                    episode_id, domain_profile, hook_pattern, metaphors_json, closing_pattern, created_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    episode_id,
                    domain_profile,
                    hook_pattern,
                    json.dumps(metaphors, ensure_ascii=False),
                    closing_pattern,
                    utc_now_iso(),
                ),
            )

    def recent_expressions(self, domain_profile: str, limit: int = 10) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT episode_id, hook_pattern, metaphors_json, closing_pattern, created_at
                FROM expression_memory
                WHERE domain_profile = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (domain_profile, limit),
            ).fetchall()
            return [
                {
                    "episode_id": r["episode_id"],
                    "hook_pattern": r["hook_pattern"],
                    "metaphors": json.loads(r["metaphors_json"] or "[]"),
                    "closing_pattern": r["closing_pattern"],
                    "created_at": r["created_at"],
                }
                for r in rows
            ]

    def add_script_edit_log(
        self,
        *,
        episode_id: str,
        module_index: int,
        before_text: str,
        after_text: str,
        diff_unified: str,
        edit_ratio: float,
        note: str = "",
    ) -> int:
        with self._conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO script_edit_logs (
                    episode_id, module_index, before_text, after_text, diff_unified,
                    edit_ratio, note, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    episode_id,
                    module_index,
                    before_text,
                    after_text,
                    diff_unified,
                    round(float(edit_ratio), 4),
                    note,
                    utc_now_iso(),
                ),
            )
            return int(cur.lastrowid or 0)

    def get_script_edit_logs(self, episode_id: str, limit: int = 50) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM script_edit_logs WHERE episode_id = ? ORDER BY id DESC LIMIT ?",
                (episode_id, limit),
            ).fetchall()
            return [dict(r) for r in rows]

    def upsert_publish_record(
        self,
        *,
        episode_id: str,
        platform: str,
        video_fingerprint: str,
        scheduled_at: str | None,
        publish_mode: str,
        remote_object_id: str | None = None,
    ) -> dict[str, Any]:
        now = utc_now_iso()
        with self._conn() as conn:
            existing = conn.execute(
                "SELECT id FROM publish_telemetry WHERE episode_id=? AND platform=?",
                (episode_id, platform),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE publish_telemetry
                    SET video_fingerprint=?, scheduled_at=?, publish_mode=?,
                        remote_object_id=COALESCE(?, remote_object_id), updated_at=?
                    WHERE id=?
                    """,
                    (video_fingerprint, scheduled_at, publish_mode, remote_object_id, now, existing["id"]),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO publish_telemetry (
                        episode_id, platform, video_fingerprint, scheduled_at,
                        publish_mode, remote_object_id, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        episode_id,
                        platform,
                        video_fingerprint,
                        scheduled_at,
                        publish_mode,
                        remote_object_id,
                        now,
                        now,
                    ),
                )
            row = conn.execute(
                "SELECT * FROM publish_telemetry WHERE episode_id=? AND platform=?",
                (episode_id, platform),
            ).fetchone()
            return dict(row)

    def list_publish_records(
        self,
        *,
        episode_id: str | None = None,
        platform: str | None = None,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if episode_id:
            clauses.append("episode_id = ?")
            params.append(episode_id)
        if platform:
            clauses.append("platform = ?")
            params.append(platform)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._conn() as conn:
            rows = conn.execute(
                f"SELECT * FROM publish_telemetry {where} ORDER BY updated_at DESC",
                tuple(params),
            ).fetchall()
            out: list[dict[str, Any]] = []
            for r in rows:
                d = dict(r)
                for col in ("metrics_t1_json", "metrics_t3_json", "metrics_t7_json"):
                    d[col.replace("_json", "")] = json.loads(d.get(col) or "{}")
                out.append(d)
            return out

    def update_publish_metrics(
        self,
        *,
        episode_id: str,
        platform: str,
        window: str,
        metrics: dict[str, Any],
    ) -> dict[str, Any]:
        col_map = {"t1": "metrics_t1_json", "t3": "metrics_t3_json", "t7": "metrics_t7_json"}
        col = col_map.get(window.lower())
        if not col:
            raise ValueError("window must be t1, t3, or t7")
        with self._conn() as conn:
            row = conn.execute(
                "SELECT id FROM publish_telemetry WHERE episode_id=? AND platform=?",
                (episode_id, platform),
            ).fetchone()
            if not row:
                raise KeyError(f"No publish record for {episode_id}/{platform}")
            conn.execute(
                f"UPDATE publish_telemetry SET {col}=?, updated_at=? WHERE id=?",
                (json.dumps(metrics, ensure_ascii=False), utc_now_iso(), row["id"]),
            )
            updated = conn.execute("SELECT * FROM publish_telemetry WHERE id=?", (row["id"],)).fetchone()
            return dict(updated)
