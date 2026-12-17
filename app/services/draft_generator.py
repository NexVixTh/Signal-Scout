from fastapi import HTTPException

from app.models.tables import Claim, Decision, Investor, Startup


def generate_draft(
    decision: Decision,
    startup: Startup,
    investor: Investor,
    claims: list[Claim],
) -> tuple[str, str]:
    if decision.decision != "approve":
        raise HTTPException(status_code=400, detail="An approved decision is required to create a draft")
    verified = [claim for claim in claims if claim.verified and claim.assessment == "match"]
    evidence = (
        f"I noticed your interest in {verified[0].value.lower()}."
        if verified
        else f"I would value the opportunity to explore whether {startup.name} may align with your investment focus."
    )
    subject = f"{startup.name} | {startup.subsector} opportunity"
    body = (
        f"Hi {investor.name} team,\n\n"
        f"I'm reaching out to introduce {startup.name}. {startup.description.strip()}\n\n"
        f"{evidence} We are building for the {startup.industry} sector and are currently at "
        f"the {startup.stage} stage{f' with a target raise of {startup.target_raise}' if startup.target_raise else ''}.\n\n"
        "Would you be open to a brief conversation? I would be glad to share more context.\n\n"
        "Best,\n[Your name]"
    )
    return subject, body
