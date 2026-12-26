"""Runnable local Tk scratchpad: actual controls, scoped review, optional capture.

Default is offline. No desktop-wide injection, file access or network server.
Run python -m laap.agi.realtime_desktop_tk
"""
from __future__ import annotations

import argparse
import asyncio
import os
import tkinter as tk
from tkinter import ttk, messagebox

from laap.agi.realtime_desktop import (
    DesktopSession, Scratchpad, CaptureSampler, TEXT_CAP, MARK_CAP, valid_text,
    demo_gateway,
)
from laap.agi.realtime_fabric import Journal, Runtime
from laap.agi.realtime_media import Mailbox, CognitiveScheduler, Modality, Publish
from laap.agi.realtime_gateway import Gateway, OpenAIResponses


class TkSurface:
    """Tk variables are the actual local UI state; all calls use the UI thread."""
    def __init__(self, parent):
        self.state = Scratchpad()
        self.text = tk.StringVar(master=parent, value="")
        self.mark = tk.BooleanVar(master=parent, value=False)
        self._updating = False
        self.panel = ttk.Frame(parent, padding=12)
        self.panel.pack(fill="x")
        ttk.Label(self.panel, text="LAAP scratchpad — local data only").pack(anchor="w")
        validator = (self.panel.register(valid_text), "%P")
        self.entry = ttk.Entry(self.panel, textvariable=self.text, width=48,
                               validate="key", validatecommand=validator)
        self.entry.pack(fill="x", pady=8)
        self.checkbox = ttk.Checkbutton(self.panel, text="Marked", variable=self.mark)
        self.checkbox.pack(anchor="w")
        self.text.trace_add("write", self._on_text)
        self.mark.trace_add("write", self._on_mark)

    def _on_text(self, *_):
        if not self._updating:
            value = self.text.get()
            if not valid_text(value):
                self._sync()
                return
            self.state.set_user_value(TEXT_CAP, value)

    def _on_mark(self, *_):
        if not self._updating:
            self.state.set_user_value(MARK_CAP, self.mark.get())

    def _sync(self):
        snapshot = self.state.snapshot()
        self._updating = True
        try:
            if self.text.get() != snapshot.text:
                self.text.set(snapshot.text)
            if self.mark.get() != snapshot.marked:
                self.mark.set(snapshot.marked)
        finally:
            self._updating = False

    def snapshot(self):
        # Read actual widget variables as well as the backing revision.
        snapshot = self.state.snapshot()
        if self.text.get() != snapshot.text or self.mark.get() != snapshot.marked:
            raise RuntimeError("widget state mismatch")
        return snapshot

    def compare_and_set(self, version, capability, value):
        self.snapshot()
        self.state.compare_and_set(version, capability, value)
        self._sync()
        return self.snapshot()


async def app(root, gateway, *, remote=False):
    surface = TkSurface(root)
    journal = Journal(":memory:")
    box = Mailbox("scratchpad", max_bytes=4 * 1024 * 1024)
    scheduler = CognitiveScheduler(box, timeout=15 if remote else 2)
    desktop = DesktopSession(surface, Runtime(journal), box, scheduler)
    sampler = CaptureSampler()
    root.title("LAAP V7.1c — scoped desktop")
    intent = tk.StringVar(master=root, value="text:hello")
    status = tk.StringVar(master=root, value="Ready")
    review_text = tk.StringVar(master=root, value="No pending review")
    ttk.Label(root, text=("REMOTE INTENT: scratchpad text + intent sent to configured model"
                         if remote else "Offline demo provider — no network")).pack(anchor="w", padx=12)
    ttk.Entry(root, textvariable=intent, width=48).pack(fill="x", padx=12, pady=5)
    buttons = ttk.Frame(root, padding=6)
    buttons.pack(fill="x")
    work: set[asyncio.Task] = set()
    closing = False
    displayed_token = None

    def show_review():
        nonlocal displayed_token
        review = desktop.review
        displayed_token = review.token if review else None
        review_text.set(review.summary() if review else "No pending review")
        approve_btn.configure(state="normal" if review else "disabled")

    def submit():
        try:
            status.set(desktop.submit(intent.get()).value)
        except Exception:
            status.set("Request rejected")
        show_review()

    def sink(event, context, result):
        desktop.accept(event, context, result)
        if desktop.observation:
            status.set(desktop.observation[:240])
            desktop.observation = None
        show_review()

    async def apply(token):
        try:
            receipt = await desktop.approve(token)
            status.set(f"{receipt.status}: {receipt.detail}")
        except asyncio.CancelledError:
            status.set("Action interrupted")
            raise
        except Exception:
            status.set("Action failed; inspect runtime")
        finally:
            show_review()

    def approve():
        if displayed_token:
            token = displayed_token
            approve_btn.configure(state="disabled")
            task = asyncio.create_task(apply(token))
            work.add(task)
            task.add_done_callback(work.discard)

    def reject():
        desktop.reject()
        show_review()

    def stop():
        try:
            desktop.takeover()
            status.set("Paused; explicit resume required")
        except Exception:
            status.set("Takeover failed; stop session")
        show_review()

    def resume():
        try:
            desktop.resume()
            status.set("Resumed")
        except Exception:
            status.set("Cannot resume: unresolved action or active work")

    def capture():
        # No remote screenshot route in this app. Capture only after local
        # confirmation; overlapping windows may still be visible in the region.
        if remote:
            status.set("Screenshot disabled in remote mode")
            return
        if not messagebox.askyesno("Local capture", "Capture visible scratchpad panel once? "
                                   "Ensure no other window overlaps this region.", parent=root):
            return
        root.update_idletasks()
        if not surface.panel.winfo_ismapped():
            status.set("Panel not visible")
            return
        x, y = surface.panel.winfo_rootx(), surface.panel.winfo_rooty()
        w, h = surface.panel.winfo_width(), surface.panel.winfo_height()
        try:
            shot = sampler.sample((x, y, x+w, y+h))
            if shot:
                status.set(desktop.submit_capture(shot.png, captured_at=shot.captured_at).value)
            else:
                status.set("Unchanged or throttled")
        except Exception:
            status.set("Capture unavailable (Pillow, permissions or display geometry)")

    def close():
        nonlocal closing
        closing = True
        desktop.close()

    for label, callback in (("Propose", submit), ("Reject", reject), ("Pause", stop),
                            ("Resume", resume), ("Capture local", capture)):
        ttk.Button(buttons, text=label, command=callback).pack(side="left")
    approve_btn = ttk.Button(root, text="Approve displayed effect once", command=approve,
                             state="disabled")
    approve_btn.pack(padx=12, pady=5)
    ttk.Label(root, textvariable=review_text, wraplength=550).pack(fill="x", padx=12)
    ttk.Label(root, textvariable=status, wraplength=550).pack(fill="x", padx=12, pady=8)
    root.protocol("WM_DELETE_WINDOW", close)
    service = asyncio.create_task(scheduler.serve(gateway.handle, sink))
    try:
        while not closing:
            root.update()
            await asyncio.sleep(.02)
    finally:
        desktop.close()
        await asyncio.gather(service, *work, return_exceptions=True)
        journal.close()
        root.destroy()


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--openai-model", help="Explicitly configured Responses model ID")
    parser.add_argument("--allow-remote-intent", action="store_true",
                        help="Consent to sending intent and scratchpad values to OpenAI")
    args = parser.parse_args()
    if bool(args.openai_model) != args.allow_remote_intent:
        parser.error("remote model and explicit remote-intent consent must both be set")
    if args.openai_model:
        key = os.environ.get("OPENAI_API_KEY")
        if not key:
            parser.error("OPENAI_API_KEY is required")
        import aiohttp
        async with aiohttp.ClientSession(trust_env=False,
                timeout=aiohttp.ClientTimeout(total=15)) as session:
            from laap.agi.realtime_gateway import Budget
            gateway = Gateway(budget=Budget(max_attempts=1, attempt_seconds=12))
            gateway.register("configured", OpenAIResponses(session, key, args.openai_model))
            gateway.route("scratchpad", "desktop-intent", Modality.INTENT, ("configured",))
            await app(tk.Tk(), gateway, remote=True)
    else:
        await app(tk.Tk(), demo_gateway("scratchpad"))


if __name__ == "__main__":
    asyncio.run(main())
