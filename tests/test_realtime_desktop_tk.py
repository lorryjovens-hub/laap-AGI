import asyncio
import os
import unittest

from laap.agi.realtime_desktop import DesktopSession, TEXT_CAP, capture_region, demo_gateway
from laap.agi.realtime_fabric import Journal, Runtime
from laap.agi.realtime_media import Mailbox, CognitiveScheduler


@unittest.skipUnless(os.environ.get("LAAP_TK_TEST") == "1", "requires explicit graphical test")
class RealTkTests(unittest.IsolatedAsyncioTestCase):
    async def test_actual_widget_mutation_and_capture(self):
        import tkinter as tk
        from laap.agi.realtime_desktop_tk import TkSurface
        root = tk.Tk()
        journal = Journal(":memory:")
        desktop = None
        task = None
        try:
            surface = TkSurface(root)
            root.update()
            box = Mailbox("desk")
            scheduler = CognitiveScheduler(box)
            desktop = DesktopSession(surface, Runtime(journal), box, scheduler)
            gateway = demo_gateway("desk")
            ready = asyncio.Event()
            def sink(event, context, result):
                desktop.accept(event, context, result)
                ready.set()
            task = asyncio.create_task(scheduler.serve(gateway.handle, sink))
            desktop.submit("text:widget")
            await asyncio.wait_for(ready.wait(), 1)
            self.assertEqual(surface.entry.get(), "")
            self.assertEqual((await desktop.approve(desktop.review.token)).status, "verified")
            self.assertEqual(surface.entry.get(), "widget")
            before = surface.snapshot().version
            surface.entry.insert("end", "!")
            self.assertNotEqual(surface.snapshot().version, before)
            self.assertEqual(surface.snapshot().text, "widget!")
            root.update()
            x,y = surface.panel.winfo_rootx(), surface.panel.winfo_rooty()
            w,h = surface.panel.winfo_width(), surface.panel.winfo_height()
            shot = capture_region((x,y,x+w,y+h))
            self.assertTrue(shot.png.startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertGreater(len(shot.png), 100)
        finally:
            if desktop:
                desktop.close()
            if task:
                await asyncio.wait_for(task, 2)
            journal.close()
            root.destroy()
