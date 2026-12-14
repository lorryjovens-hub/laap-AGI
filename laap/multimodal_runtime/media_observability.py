from __future__ import annotations
from dataclasses import dataclass,field
from typing import Any
import time
@dataclass
class MediaMetrics:
    sessions:int=0
    audio_packets:int=0
    video_frames:int=0
    asr_partial:int=0
    asr_final:int=0
    tts_chunks:int=0
    interrupts:int=0
    dropped_chunks:int=0
    first_asr_ms:float|None=None
    first_tts_ms:float|None=None
    render_ms:float|None=None
    gpu_frame_ms:float|None=None
@dataclass
class MediaTelemetry:
    metrics:MediaMetrics=field(default_factory=MediaMetrics)
    def snapshot(self)->dict[str,Any]: return self.metrics.__dict__.copy()
