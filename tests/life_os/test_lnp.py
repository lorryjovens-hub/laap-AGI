from laap.life_os.lnp import LNPCodec
from laap.life_os.models import Event
def test_lnp_envelope():
    e=Event("sensor.event","phone-1",{"kind":"person.detected"},life_id="life-1",sequence=7)
    msg=LNPCodec.encode(e)
    assert msg["protocol_version"]=="lnp/v0"
    assert msg["message_type"]=="sensor.event"
    assert msg["sequence"]==7
