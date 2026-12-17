import re
from urllib.parse import urlsplit

from sqlmodel import Session, select

from app.models.tables import Investor

_COMMON_SECOND_LEVEL_SUFFIXES = {"co.in", "com.au", "co.uk", "org.uk", "com.sg"}


def investor_domain_key(url: str) -> tuple[str, str]:
    hostname = (urlsplit(url).hostname or "").lower().rstrip(".")
    labels = hostname.split(".")
    if len(labels) >= 3 and ".".join(labels[-2:]) in _COMMON_SECOND_LEVEL_SUFFIXES:
        root = ".".join(labels[-3:])
    else:
        root = ".".join(labels[-2:]) if len(labels) >= 2 else hostname
    return hostname, root


def _display_name(title: str, domain: str) -> str:
    cleaned = re.sub(r"\s+", " ", title).strip()
    for suffix in (" | Home", " - Home", " | Official Website", " - Official Website"):
        if cleaned.lower().endswith(suffix.lower()):
            cleaned = cleaned[: -len(suffix)].strip()
    if not cleaned or len(cleaned) > 120:
        label = domain.split(".")[0]
        return label.replace("-", " ").title()
    return cleaned


def get_or_create_investor(session: Session, url: str, title: str) -> Investor:
    domain, domain_key = investor_domain_key(url)
    investor = session.exec(select(Investor).where(Investor.domain_key == domain_key)).first()
    if investor:
        return investor
    investor = Investor(name=_display_name(title, domain), domain=domain, domain_key=domain_key)
    session.add(investor)
    session.flush()
    return investor
