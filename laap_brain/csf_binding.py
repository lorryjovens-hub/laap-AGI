"""Explicit event-bus binding with bounded coalescing and visible failures."""
import threading
import time
import uuid


class BusBinding:
    """The host opts in after loading its real memory authority.
    Subscribe to CognitiveBus CYCLE_TICK; coalesce rather than block its callback.
    Stop must be called before host migration. No execution from this observer.
    """
    def __init__(self, publisher, event_type, context, *, interval=0.25):
        if not 0.05 <= interval <= 60:
            raise ValueError("invalid interval")
        self.publisher = publisher
        self.event_type = event_type
        self.context = context
        self.interval = interval
        self.name = "csf-" + uuid.uuid4().hex
        self.pending = threading.Event()
        self.stopped = threading.Event()
        self.thread = None
        self.published = 0
        self.failures = 0
        self.last_error = None

    def _notice(self, event):
        self.pending.set()

    def start(self):
        if self.thread is not None:
            raise RuntimeError("binding already started")
        self.publisher.bus.subscribe(self.name, self.event_type, self._notice)
        self.thread = threading.Thread(target=self._run, daemon=True, name=self.name)
        self.thread.start()

    def _run(self):
        while not self.stopped.is_set():
            if not self.pending.wait(0.2):
                continue
            self.pending.clear()
            if self.stopped.is_set():
                break
            try:
                j = self.publisher.journal
                page = j.read(self.publisher.claim, epoch=j.epoch, limit=1)
                phase, tasks = self.context()
                self.publisher.publish(event_id=uuid.uuid4().hex, expected_seq=page["head"],
                                       phase=phase, task_refs=tasks)
                self.published += 1
                self.last_error = None
            except Exception as exc:
                self.failures += 1
                self.last_error = type(exc).__name__
            self.stopped.wait(self.interval)

    def stop(self, timeout=6):
        if self.thread is None:
            return
        self.publisher.bus.unsubscribe(self.name, self.event_type)
        self.stopped.set()
        self.pending.set()
        self.thread.join(timeout)
        if self.thread.is_alive():
            raise RuntimeError("publisher not quiescent")
