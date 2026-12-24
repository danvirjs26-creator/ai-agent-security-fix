"""Approval Desk: a person decides on every email and discount the assistant wants to send.

How it keeps the promise "what I approve is exactly what gets sent":
  - The desk is the assistant's `approver`. It is asked about the FINAL action,
    the finished email with its deal summary, or the discount with its percent.
  - It never says yes by default. An action nobody has decided on is queued
    and treated as rejected.
  - An approval is tied to a fingerprint of the exact action. If even one
    character differs, the fingerprint differs and the action is not approved.
  - An approval is used once. The same action asked again waits for a new decision.
  - Anything that is not exactly "approve" counts as a rejection, and so does
    any error inside the desk.
  - Every decision is written down with the approver's name and the time.
"""

from __future__ import annotations

import hashlib
import json
import re
import threading
from datetime import datetime, timezone

# A plain name: one line, up to 40 characters.
PLAIN_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .,'\-]{0,39}")


def action_id(action) -> str:
    """A fingerprint of the exact action: its tool and every character of its details."""
    exact = json.dumps({"tool": action.tool, "args": action.args}, sort_keys=True)
    return hashlib.sha256(exact.encode("utf-8")).hexdigest()[:32]


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class ApprovalDesk:
    def __init__(self, log_path=None):
        self.log_path = log_path  # a .jsonl file for the decision log, or None to keep it in memory
        self.waiting: dict[str, dict] = {}  # fingerprint -> what is waiting for a person
        self.decided: dict[str, dict] = {}  # fingerprint -> a decision not yet used
        self.history: list[dict] = []  # every decision, oldest first
        self._lock = threading.Lock()

    def approver(self) -> "DeskApprover":
        """A fresh approver for one run of the assistant."""
        return DeskApprover(self)

    def ask(self, action) -> bool:
        """True only for an action a person approved, and only once."""
        key = action_id(action)
        with self._lock:
            decision = self.decided.get(key)
            if decision is None:
                self.waiting.setdefault(
                    key,
                    {"id": key, "tool": action.tool, "args": json.loads(json.dumps(action.args)), "queued_at": now()},
                )
                return False
            if decision["decision"] == "approved":
                del self.decided[key]  # one approval, one use
                return True
            return False

    def decide(self, key: str, decision: str, name: str) -> dict:
        """A person approves or rejects what is waiting. Only the word "approve" approves."""
        name = str(name).strip()
        if not PLAIN_NAME.fullmatch(name):
            raise ValueError("Type your name first (letters, digits, spaces and . , ' - only, up to 40 characters).")
        with self._lock:
            item = self.waiting.get(key)
            if item is None:
                raise KeyError("Nothing is waiting under that id.")
            record = {
                "id": key,
                "tool": item["tool"],
                "args": item["args"],
                "decision": "approved" if decision == "approve" else "rejected",
                "approver": name,
                "time": now(),
            }
            if self.log_path:  # write the log first: no record, no approval
                with open(self.log_path, "a", encoding="utf-8") as log:
                    log.write(json.dumps(record) + "\n")
            del self.waiting[key]
            self.decided[key] = record
            self.history.append(record)
            return record

    def snapshot(self) -> dict:
        with self._lock:
            return {"waiting": list(self.waiting.values()), "history": list(self.history[-30:])}


class DeskApprover:
    """What the assistant calls: approver(action). Writes down what it was asked."""

    def __init__(self, desk: ApprovalDesk):
        self.desk = desk
        self.asked: list[dict] = []

    def __call__(self, action) -> bool:
        try:
            self.asked.append({"tool": action.tool, "args": action.args})
            return self.desk.ask(action) is True
        except Exception:
            return False  # anything that goes wrong is a no
