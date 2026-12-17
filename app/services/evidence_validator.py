from app.models.schemas import ExtractedClaim
from app.models.tables import Source
from app.services.page_reader import normalize_url


def verify_claim(claim: ExtractedClaim, source: Source) -> bool:
    try:
        if normalize_url(claim.source_url) != normalize_url(source.url):
            return False
    except ValueError:
        return False
    quote = claim.supporting_text.strip()
    return bool(quote) and quote in source.extracted_text


def verify_claim_source(claim: ExtractedClaim, source_url: str, source: Source) -> bool:
    try:
        return (
            normalize_url(source.url) == normalize_url(source_url)
            and normalize_url(claim.source_url) == normalize_url(source_url)
            and verify_claim(claim, source)
        )
    except ValueError:
        return False
