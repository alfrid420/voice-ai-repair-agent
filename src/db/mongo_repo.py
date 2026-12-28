"""MongoDB repository with local JSON fallback for call transcripts, JSON, and logs."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from pymongo import MongoClient

from src.config import MONGO_DB_NAME, MONGO_URI, PROJECT_ROOT


class MongoRepo:
    """Document store for unstructured call transcripts, extracted JSON, and decision logs."""

    def __init__(self, uri: str = MONGO_URI, db_name: str = MONGO_DB_NAME, force_local: bool = False) -> None:
        self.backend_name = "mongodb"
        self._client: Optional[MongoClient] = None
        self._db = None
        self._local_path = PROJECT_ROOT / "outputs" / "mongo_local_store.json"

        if not force_local:
            try:
                client = MongoClient(uri, serverSelectionTimeoutMS=1500)
                client.admin.command("ping")
                self._client = client
                self._db = client[db_name]
            except Exception:
                self._client = None

        if self._client is None:
            self.backend_name = "local-json-fallback"
            self._local_path.parent.mkdir(parents=True, exist_ok=True)
            if not self._local_path.exists():
                self._write_local({"call_transcripts": [], "extracted_details": [], "agent_decision_logs": []})

    def _read_local(self) -> dict[str, list[dict[str, Any]]]:
        return json.loads(self._local_path.read_text(encoding="utf-8"))

    def _write_local(self, data: dict[str, list[dict[str, Any]]]) -> None:
        self._local_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def reset(self) -> None:
        if self._db is not None:
            for col in ("call_transcripts", "extracted_details", "agent_decision_logs"):
                self._db[col].delete_many({})
        else:
            self._write_local({"call_transcripts": [], "extracted_details": [], "agent_decision_logs": []})

    def _insert(self, collection: str, doc: dict[str, Any]) -> None:
        doc = {**doc, "created_at": datetime.now(timezone.utc).isoformat()}
        if self._db is not None:
            self._db[collection].insert_one(doc)
        else:
            data = self._read_local()
            data.setdefault(collection, []).append(doc)
            self._write_local(data)

    def save_call_transcript(
        self, visit_id: str, customer_id: str, transcript: list[dict[str, str]], outcome: str
    ) -> None:
        self._insert(
            "call_transcripts",
            {
                "visit_id": visit_id,
                "customer_id": customer_id,
                "outcome": outcome,
                "turns": transcript,
            },
        )

    def save_extracted_json(self, visit_id: str, customer_id: str, extracted: dict[str, Any]) -> None:
        self._insert(
            "extracted_details",
            {
                "visit_id": visit_id,
                "customer_id": customer_id,
                "extracted": extracted,
            },
        )

    def save_decision_log(self, log_doc: dict[str, Any]) -> None:
        self._insert("agent_decision_logs", log_doc)

    def get_sample_document(self) -> Optional[dict[str, Any]]:
        """Demo query 1: return one saved document from agent_decision_logs."""
        if self._db is not None:
            return self._db["agent_decision_logs"].find_one({}, {"_id": 0})
        data = self._read_local()
        logs = data.get("agent_decision_logs", [])
        return logs[0] if logs else None

    def find_human_handoff_cases(self) -> list[dict[str, Any]]:
        """Demo query 2: find all cases sent to a human (decision == 'human_handoff')."""
        if self._db is not None:
            return list(
                self._db["agent_decision_logs"]
                .find({"decision": "human_handoff"}, {"_id": 0})
                .sort("created_at", -1)
            )
        data = self._read_local()
        return [
            d for d in data.get("agent_decision_logs", []) if d.get("decision") == "human_handoff"
        ]
