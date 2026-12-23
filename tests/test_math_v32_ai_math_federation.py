from laap_math.ai_math_federation import AIMathFederation,DEFAULT_AI_MATH_SOURCES,DEFAULT_AI_MATH_ARTIFACTS,VerificationLevel

def test_catalog_contains_rh_grh_and_major_results():
    f=AIMathFederation(DEFAULT_AI_MATH_SOURCES,DEFAULT_AI_MATH_ARTIFACTS)
    ids={a.artifact_id for a in DEFAULT_AI_MATH_ARTIFACTS}
    assert "claude-rh-grh-20261120" in ids
    assert "claude-flt-20260904" in ids
    assert "openai-navier-stokes-20260908" in ids

def test_rh_grh_is_not_silently_accepted():
    a=next(x for x in DEFAULT_AI_MATH_ARTIFACTS if x.artifact_id=="claude-rh-grh-20261120")
    assert a.verification is VerificationLevel.INDEPENDENTLY_CHECKED
    assert a.claim_status=="claimed"

def test_canonical_identity_is_deterministic():
    f=AIMathFederation(DEFAULT_AI_MATH_SOURCES,DEFAULT_AI_MATH_ARTIFACTS)
    a=DEFAULT_AI_MATH_ARTIFACTS[0]
    assert f.canonical_record(a)["canonical_id"]==f.canonical_record(a)["canonical_id"]
