import json

from laap_math.multimodal import OutputModality, OutputRequest, MultimodalOutputRouter, OutputPolicy
from laap_math.multimodal import TextRenderer, SpeechRenderer, ImageRenderer, VideoRenderer, UIStateRenderer, StructuredRenderer
from laap_math.research.persistence import ResearchStore


def router():
    return MultimodalOutputRouter([
        TextRenderer(), SpeechRenderer(), ImageRenderer(), VideoRenderer(),
        UIStateRenderer(), StructuredRenderer(),
    ])


def test_multimodal_router_produces_multiple_artifacts():
    request = OutputRequest(
        "out:1", "life:1",
        (OutputModality.TEXT, OutputModality.SPEECH, OutputModality.IMAGE, OutputModality.UI_STATE),
        "Research result",
    )
    result = router().render(request)
    assert len(result.artifacts) == 4
    assert result.digest
    assert result.policy["external_side_effects"] is False


def test_multimodal_policy_rejects_external_side_effects():
    policy = OutputPolicy(external_side_effects=True)
    try:
        policy.validate(OutputRequest("out:2","life:1",(OutputModality.TEXT,),"x"))
    except PermissionError:
        pass
    else:
        raise AssertionError("external output side effects must be rejected")


def test_multimodal_output_persists(tmp_path):
    store = ResearchStore(str(tmp_path / "output.db"))
    result = store.create_multimodal_output(
        "life:1", "Research summary",
        [OutputModality.TEXT, OutputModality.UI_STATE],
    )
    rows = store.db.execute(
        "SELECT COUNT(*) AS n FROM mug_output_artifacts WHERE request_id=?",
        (result["request_id"],),
    ).fetchone()
    assert rows["n"] == 2
