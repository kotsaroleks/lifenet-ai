from app import claim_assembly, pcr_source
from app.pcr_generator import CompletenessInfo


async def test_assemble_claim_synthetic_path(db_session, monkeypatch):
    async def fake_get_pcr(requested_call_id):
        return pcr_source.PcrSourceResult(
            call_id="bill_synth_test0001",
            requested_call_id=None,
            nemsis_elements={"eDisposition.18": "Emergent (Lights and Siren)", "eProcedures.03": "12-Lead ECG Acquisition"},
            completeness=CompletenessInfo(required_total=10, populated=10, missing=[]),
            source="synthetic",
        )

    monkeypatch.setattr(claim_assembly.pcr_source, "get_pcr", fake_get_pcr)

    row = await claim_assembly.assemble_claim(db_session, None)
    assert row.claim_id.startswith("claim_")
    assert row.call_id == "bill_synth_test0001"
    assert row.pcr_source == "synthetic"
    assert len(row.line_items) == 2
    assert row.line_items[0]["hcpcs_code"] == "A0427"  # emergent + ECG -> ALS1 emergency transport
    assert row.status == "ready_for_review"
    assert row.total_allowed_usd > 0


async def test_assemble_claim_agent02_live_path(db_session, monkeypatch):
    async def fake_get_pcr(requested_call_id):
        return pcr_source.PcrSourceResult(
            call_id="call_real01",
            requested_call_id="call_real01",
            nemsis_elements={"eDisposition.18": "Non-Emergent (No Lights or Siren)"},
            completeness=CompletenessInfo(required_total=10, populated=8, missing=["a", "b"]),
            source="agent02_live",
        )

    monkeypatch.setattr(claim_assembly.pcr_source, "get_pcr", fake_get_pcr)

    row = await claim_assembly.assemble_claim(db_session, "call_real01")
    assert row.pcr_source == "agent02_live"
    assert row.call_id == "call_real01"
    assert row.requested_call_id == "call_real01"
    assert len(row.denial_risk_flags) > 0


async def test_get_claim_round_trip(db_session, monkeypatch):
    async def fake_get_pcr(requested_call_id):
        return pcr_source.PcrSourceResult(
            call_id="bill_synth_rt",
            requested_call_id=None,
            nemsis_elements={},
            completeness=CompletenessInfo(required_total=10, populated=10, missing=[]),
            source="synthetic",
        )

    monkeypatch.setattr(claim_assembly.pcr_source, "get_pcr", fake_get_pcr)

    created = await claim_assembly.assemble_claim(db_session, None)
    fetched = await claim_assembly.get_claim(db_session, created.claim_id)
    assert fetched is not None
    assert fetched.claim_id == created.claim_id


async def test_get_claim_unknown_returns_none(db_session):
    assert await claim_assembly.get_claim(db_session, "claim_doesnotexist") is None


async def test_review_claim_approve(db_session, monkeypatch):
    async def fake_get_pcr(requested_call_id):
        return pcr_source.PcrSourceResult(
            call_id="bill_synth_approve",
            requested_call_id=None,
            nemsis_elements={},
            completeness=CompletenessInfo(required_total=10, populated=10, missing=[]),
            source="synthetic",
        )

    monkeypatch.setattr(claim_assembly.pcr_source, "get_pcr", fake_get_pcr)
    created = await claim_assembly.assemble_claim(db_session, None)

    reviewed = await claim_assembly.review_claim(db_session, created.claim_id, "approve", None)
    assert reviewed.status == "approved"
    assert reviewed.reviewed_at is not None


async def test_review_claim_hold_requires_notes_stored(db_session, monkeypatch):
    async def fake_get_pcr(requested_call_id):
        return pcr_source.PcrSourceResult(
            call_id="bill_synth_hold",
            requested_call_id=None,
            nemsis_elements={},
            completeness=CompletenessInfo(required_total=10, populated=10, missing=[]),
            source="synthetic",
        )

    monkeypatch.setattr(claim_assembly.pcr_source, "get_pcr", fake_get_pcr)
    created = await claim_assembly.assemble_claim(db_session, None)

    reviewed = await claim_assembly.review_claim(db_session, created.claim_id, "hold", "need PCS")
    assert reviewed.status == "needs_documentation"
    assert reviewed.review_notes == "need PCS"


async def test_review_claim_unknown_returns_none(db_session):
    assert await claim_assembly.review_claim(db_session, "claim_doesnotexist", "approve", None) is None
