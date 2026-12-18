# Human judgment

## What SignalScout does

- Finds public investor pages from six profile-specific searches.
- Extracts candidate facts about subsector, stage, geography, business model, and funding size.
- Accepts only claims whose source URL matches and whose quote appears verbatim in the fetched source.
- Calculates deterministic fit and evidence-coverage scores and lists mismatches and unknown fields.
- Creates an editable introduction draft only after an explicit founder approval.

## What the founder decides

The founder opens the evidence drawer, checks the external page, exact quote, and retrieval time, and decides whether the information is relevant and current. They can choose:

- **Approve**: records the decision and unlocks an editable draft.
- **Reject**: records the decision and keeps the draft locked.
- **Needs More Research**: records the request and keeps the draft locked.

Founder notes are stored with the decision. Scores do not make a decision on the founder's behalf. Fit is not a prediction of funding probability.

## External action boundary

SignalScout has no email-sending integration. Approval only unlocks a draft; the founder must review, edit, and copy it manually. The API rejects draft creation for non-approved decisions, and tests cover this gate.
