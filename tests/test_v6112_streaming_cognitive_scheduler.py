import asyncio
import unittest

from laap.multimodal_runtime.scheduler import (
    MediaClockAligner, StreamPriority, StreamingCognitiveScheduler,
)
from laap.multimodal_runtime.streaming import StreamChunk


def chunk(stream="camera", sequence=0, timestamp=1_000, payload=b"x"):
    return StreamChunk(stream, sequence, timestamp, payload)


class TestMediaClockAligner(unittest.TestCase):
    def test_aligns_to_receiver_clock_and_is_monotonic(self):
        aligner = MediaClockAligner(smoothing=0.5)
        self.assertEqual(aligner.align("camera", 1_000, 1_100), 1_100)
        self.assertEqual(aligner.align("camera", 1_050, 1_160), 1_155)
        self.assertEqual(aligner.align("camera", 1_040, 1_170), 1_158)

    def test_rejects_extreme_clock_offset(self):
        with self.assertRaises(ValueError):
            MediaClockAligner(max_abs_offset_ms=100).align("cam", 0, 101)


class TestStreamingCognitiveScheduler(unittest.IsolatedAsyncioTestCase):
    async def test_priority_schedules_control_before_video(self):
        scheduler = StreamingCognitiveScheduler(max_queue=4)
        await scheduler.submit(chunk("video", 0), priority=StreamPriority.VIDEO, received_at_ms=1_000)
        await scheduler.submit(chunk("audio", 0), priority=StreamPriority.AUDIO, received_at_ms=1_000)
        await scheduler.submit(chunk("control", 0), priority=StreamPriority.CONTROL, received_at_ms=1_000)
        self.assertEqual((await scheduler.receive()).chunk.stream_id, "control")
        self.assertEqual((await scheduler.receive()).chunk.stream_id, "audio")
        self.assertEqual((await scheduler.receive()).chunk.stream_id, "video")

    async def test_evicts_bulk_before_video_when_control_needs_capacity(self):
        scheduler = StreamingCognitiveScheduler(max_queue=2)
        await scheduler.submit(chunk("video", 0), priority=StreamPriority.VIDEO, received_at_ms=1_000)
        await scheduler.submit(chunk("bulk", 0), priority=StreamPriority.BULK, received_at_ms=1_000)
        await scheduler.submit(chunk("control", 0), priority=StreamPriority.CONTROL, received_at_ms=1_000)
        self.assertEqual(scheduler.snapshot()["evicted_bulk"], 1)
        self.assertEqual(scheduler.queue_depth, 2)
        self.assertEqual((await scheduler.receive()).chunk.stream_id, "control")

    async def test_video_overflow_replaces_stale_video_without_blocking(self):
        scheduler = StreamingCognitiveScheduler(max_queue=1)
        await scheduler.submit(chunk("video", 0), priority=StreamPriority.VIDEO, received_at_ms=1_000)
        accepted = await scheduler.submit(chunk("video", 1), priority=StreamPriority.VIDEO, received_at_ms=1_010)
        self.assertTrue(accepted)
        self.assertEqual(scheduler.snapshot()["evicted_video"], 1)
        self.assertEqual((await scheduler.receive()).chunk.sequence, 1)

    async def test_control_waits_for_capacity_instead_of_being_dropped(self):
        scheduler = StreamingCognitiveScheduler(max_queue=1, producer_wait_timeout=1)
        await scheduler.submit(chunk("control", 0), priority=StreamPriority.CONTROL, received_at_ms=1_000)
        producer = asyncio.create_task(
            scheduler.submit(chunk("control", 1), priority=StreamPriority.CONTROL, received_at_ms=1_010)
        )
        await asyncio.sleep(0)
        self.assertFalse(producer.done())
        await scheduler.receive()
        self.assertTrue(await producer)

    async def test_cancel_removes_pending_chunks_and_blocks_future_chunks(self):
        scheduler = StreamingCognitiveScheduler(max_queue=4)
        await scheduler.submit(chunk("mic", 0), priority=StreamPriority.AUDIO, received_at_ms=1_000)
        removed = await scheduler.cancel_stream("mic")
        self.assertEqual(removed, 1)
        self.assertFalse(await scheduler.submit(chunk("mic", 1), priority=StreamPriority.AUDIO, received_at_ms=1_010))
        await scheduler.reset_stream("mic")
        self.assertTrue(await scheduler.submit(chunk("mic", 0), priority=StreamPriority.AUDIO, received_at_ms=1_020))

    async def test_duplicate_sequence_is_rejected(self):
        scheduler = StreamingCognitiveScheduler()
        await scheduler.submit(chunk("mic", 2), priority=StreamPriority.AUDIO, received_at_ms=1_000)
        with self.assertRaises(ValueError):
            await scheduler.submit(chunk("mic", 2), priority=StreamPriority.AUDIO, received_at_ms=1_010)

    async def test_close_unblocks_receivers_and_discards_pending_by_default(self):
        scheduler = StreamingCognitiveScheduler()
        waiter = asyncio.create_task(scheduler.receive())
        await asyncio.sleep(0)
        await scheduler.close()
        self.assertIsNone(await waiter)
        with self.assertRaises(RuntimeError):
            await scheduler.submit(chunk(), priority=StreamPriority.AUDIO, received_at_ms=1_000)

    async def test_video_gets_service_after_bounded_high_priority_burst(self):
        scheduler = StreamingCognitiveScheduler(max_queue=32, max_high_priority_burst=2)
        await scheduler.submit(chunk("video", 0), priority=StreamPriority.VIDEO, received_at_ms=1_000)
        for i in range(3):
            await scheduler.submit(chunk("control", i), priority=StreamPriority.CONTROL, received_at_ms=1_000+i)
        first = await scheduler.receive()
        second = await scheduler.receive()
        third = await scheduler.receive()
        self.assertEqual(first.chunk.stream_id, "control")
        self.assertEqual(second.chunk.stream_id, "control")
        self.assertEqual(third.chunk.stream_id, "video")


if __name__ == "__main__":
    unittest.main()
