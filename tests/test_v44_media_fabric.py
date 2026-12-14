import asyncio
from laap.multimodal_runtime.media_fabric import MediaFabric,MediaKind,MediaTrack,MediaTransport,StreamDirection
from laap.multimodal_runtime.streaming import StreamChunk,StreamController

def test_media_fabric_session_and_capabilities():
    f=MediaFabric()
    s=f.create_session("life:1",MediaTransport.WEBRTC,(MediaTrack("a",MediaKind.AUDIO,StreamDirection.BIDIRECTIONAL,"opus"),))
    assert s.session_id in f.sessions
    assert f.capabilities()["raw_media_server_copy"] is False

def test_realtime_queue_drops_oldest():
    async def run():
        c=StreamController(max_queue=1)
        await c.push(StreamChunk("s",1,1,b"a"))
        await c.push(StreamChunk("s",2,2,b"b"))
        x=await c.pop()
        assert x.sequence==2 and c.dropped==1
    asyncio.run(run())
