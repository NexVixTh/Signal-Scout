from app.models.schemas import ExtractedClaim
from app.models.tables import Source
from app.services.evidence_validator import verify_claim, verify_claim_source


def make_source():
    return Source(
        research_run_id=1,
        investor_id=1,
        url="https://fund.example/thesis",
        normalized_url="https://fund.example/thesis",
        title="Investment thesis",
        extracted_text="We invest in early-stage fintech companies across India.",
    )


def make_claim(**overrides):
    values = {
        "source_url": "https://fund.example/thesis",
        "criterion": "industry_subsector",
        "value": "Fintech",
        "assessment": "match",
        "supporting_text": "We invest in early-stage fintech companies across India.",
        "confidence": 0.9,
    }
    return ExtractedClaim(**(values | overrides))


def test_verifies_exact_verbatim_quote_from_matching_source():
    source = make_source()
    claim = make_claim()

    assert verify_claim(claim, source)
    assert verify_claim_source(claim, source.url + "?utm_campaign=one", source)


def test_rejects_paraphrase_and_wrong_source_url():
    source = make_source()

    assert not verify_claim(make_claim(supporting_text="We invest in fintech in India."), source)
    assert not verify_claim_source(
        make_claim(source_url="https://other.example/thesis"),
        "https://other.example/thesis",
        source,
    )
