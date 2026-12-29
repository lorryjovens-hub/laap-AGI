"""Atomic per-body checkpoint of validated CSF projection, never dispatches."""
import json
import os
import tempfile
from pathlib import Path
from laap_brain.csf_client import Cursor, accept_page
from laap_brain.csf_stream import StreamError


class Checkpoint:
    def __init__(self, path, initial):
        self.path = Path(path)
        self.initial = initial

    def load(self):
        try:
            if not self.path.exists():
                return self.initial, None
            with self.path.open("rb") as f:
                raw = f.read(262145)
            if len(raw) > 262144:
                raise ValueError
            obj = json.loads(raw)
            cursor = Cursor(**obj["cursor"])
            if (cursor.brain_id, cursor.epoch) != (self.initial.brain_id, self.initial.epoch):
                raise ValueError
            frame = obj["frame"]
            if frame is not None:
                # Validate last frame as a one-frame page against the previous cursor.
                before = Cursor(cursor.brain_id, cursor.epoch, cursor.seq-1, 0)
                page = {"schema": "laap.csf.stream/1", "brain_id": cursor.brain_id,
                        "epoch": cursor.epoch, "head": cursor.seq, "cursor": cursor.seq,
                        "has_more": False, "shouldDispatchAction": False, "frames": [frame]}
                if accept_page(before, page) != cursor:
                    raise ValueError
            elif cursor != self.initial:
                raise ValueError
            return cursor, frame
        except (OSError, ValueError, KeyError, TypeError):
            raise StreamError("checkpoint_unavailable") from None

    def apply(self, previous, page):
        # One writer per checkpoint, caller serializes calls. Checkpoint and
        # latest frame are persisted together before acknowledging the new cursor.
        current, latest = self.load()
        if current != previous:
            raise StreamError("checkpoint_conflict")
        next_cursor = accept_page(current, page)
        if page["frames"]:
            latest = page["frames"][-1]
        if next_cursor == current:
            return current, latest
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".csf-", dir=self.path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump({"cursor": vars(next_cursor), "frame": latest}, f,
                          ensure_ascii=True, allow_nan=False)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.path)
            if os.name == "posix":
                d = os.open(self.path.parent, os.O_RDONLY)
                try:
                    os.fsync(d)
                finally:
                    os.close(d)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        return next_cursor, latest
