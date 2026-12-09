"""Small JSON-backed store for AI-generated question drafts and review decisions."""
from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_DEFAULT_PATH = Path(__file__).resolve().parents[2] / "data" / "ai_generated" / "question_drafts.json"
_LOCK = threading.RLock()


class QuestionDraftStore:
    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path or os.getenv("ECOQUIZ_DRAFTS_PATH", str(_DEFAULT_PATH)))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._write([])

    def _read(self) -> list[dict[str, Any]]:
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            return []
        return payload if isinstance(payload, list) else []

    def _write(self, rows: list[dict[str, Any]]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(self.path.suffix + ".tmp")
        temp.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temp.replace(self.path)

    def add_set(self, *, draft_id: str, learner_id: str, context: dict[str, Any], questions: list[dict[str, Any]], generation: dict[str, Any]) -> dict[str, Any]:
        row = {
            "draft_id": draft_id, "learner_id": learner_id,
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "status": "PENDING_REVIEW", "profile_scope": context.get("profile_scope", {}),
            "topic": context.get("topic", {}), "sources": context.get("sources", []),
            "generation": generation,
            "questions": [
                {**question, "question_id": f"{draft_id}-{index:02d}", "editorial_status": "AI_DRAFT_REVIEW_REQUIRED", "review_status": "PENDING_REVIEW"}
                for index, question in enumerate(questions, start=1)
            ],
        }
        with _LOCK:
            rows = self._read()
            rows.append(row)
            self._write(rows)
        return row

    def list_for_learner(self, learner_id: str, *, status: str | None = None) -> list[dict[str, Any]]:
        with _LOCK:
            rows = self._read()
        selected = [row for row in rows if row.get("learner_id") == learner_id]
        if status:
            selected = [row for row in selected if row.get("status") == status]
        return selected[-50:][::-1]

    def list_pending_for_review(self) -> list[dict[str, Any]]:
        with _LOCK:
            rows = self._read()
        pending = [row for row in rows if row.get("status") in {"PENDING_REVIEW", "PARTIALLY_REVIEWED"}]
        return pending[-100:][::-1]

    def review_question(self, *, draft_id: str, question_id: str, decision: str, reviewer_note: str = "", reviewed_by: str = "EDUCATOR_TOKEN") -> dict[str, Any] | None:
        with _LOCK:
            rows = self._read()
            target = None
            for row in rows:
                if row.get("draft_id") == draft_id:
                    for question in row.get("questions", []):
                        if question.get("question_id") == question_id:
                            question["review_status"] = decision
                            question["reviewer_note"] = reviewer_note[:500]
                            question["reviewed_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
                            question["editorial_status"] = "APPROVED_FOR_MANUAL_EXPORT" if decision == "APPROVED" else "REJECTED"
                            question["reviewed_by"] = reviewed_by[:100]
                            target = row
                            break
                    if target:
                        statuses = [q.get("review_status") for q in row.get("questions", [])]
                        if statuses and all(value == "APPROVED" for value in statuses):
                            row["status"] = "APPROVED_FOR_MANUAL_EXPORT"
                        elif statuses and all(value in {"APPROVED", "REJECTED"} for value in statuses):
                            row["status"] = "REVIEWED"
                        elif any(value in {"APPROVED", "REJECTED"} for value in statuses):
                            row["status"] = "PARTIALLY_REVIEWED"
                    break
            if target:
                self._write(rows)
            return target

    def delete_for_learner(self, learner_id: str) -> int:
        """Erase every locally stored draft belonging to a deleted learner profile."""
        with _LOCK:
            rows = self._read()
            retained = [row for row in rows if row.get("learner_id") != learner_id]
            removed = len(rows) - len(retained)
            if removed:
                self._write(retained)
            return removed

    def approved_questions(self, learner_id: str) -> list[dict[str, Any]]:
        rows = self.list_for_learner(learner_id)
        return [
            {**question, "draft_id": row.get("draft_id"), "profile_scope": row.get("profile_scope"), "topic": row.get("topic")}
            for row in rows for question in row.get("questions", [])
            if question.get("review_status") == "APPROVED"
        ]
