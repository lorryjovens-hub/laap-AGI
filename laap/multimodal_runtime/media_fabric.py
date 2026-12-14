from __future__ import annotations
from dataclasses import dataclass,field
from enum import Enum
from typing import Any
import hashlib,json,time,uuid

class MediaTransport(str,Enum):
    WEBRTC="webrtc"; WEBTRANSPORT="webtransport"; WEBSOCKET="websocket"
class MediaKind(str,Enum):
    AUDIO="audio"; VIDEO="video"; SCREEN="screen"; DATA="data"
class StreamDirection(str,Enum):
    UP="up"; DOWN="down"; BIDIRECTIONAL="bidirectional"

@dataclass(frozen=True)
class MediaTrack:
    track_id:str
    kind:MediaKind
    direction:StreamDirection
    codec:str
    sample_rate:int|None=None
    width:int|None=None
    height:int|None=None
    fps:float|None=None
    encrypted:bool=True
    metadata:dict[str,Any]=field(default_factory=dict)

@dataclass(frozen=True)
class MediaSession:
    session_id:str
    life_id:str
    transport:MediaTransport
    tracks:tuple[MediaTrack,...]
    created_at:float
    session_token:str

@dataclass
class MediaFabric:
    """Control-plane contract for realtime media; raw media remains on media edge."""
    sessions:dict[str,MediaSession]=field(default_factory=dict)
    def create_session(self,life_id:str,transport:MediaTransport=MediaTransport.WEBRTC,tracks:tuple[MediaTrack,...]=())->MediaSession:
        sid=f"media:{uuid.uuid4().hex}"
        raw=f"{sid}:{life_id}:{transport.value}:{time.time_ns()}".encode()
        token=hashlib.sha256(raw).hexdigest()
        s=MediaSession(sid,life_id,transport,tracks,time.time(),token)
        self.sessions[sid]=s
        return s
    def close_session(self,session_id:str)->None:
        self.sessions.pop(session_id,None)
    def capabilities(self)->dict[str,Any]:
        return {"transports":[x.value for x in MediaTransport],"kinds":[x.value for x in MediaKind],"raw_media_server_copy":False,"encryption_required":True}
