import json

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlmodel import Session, select

from app.models.database import get_session
from app.models.schemas import ResearchEventRead, ResearchStarted, ResearchStatusRead, SourceRead
from app.models.tables import ResearchEvent, ResearchRun, Source, Startup, utc_now
from app.services.research_pipeline import run_research

router = APIRouter(prefix="/api/research", tags=["research"])


@router.post("/{startup_id}", response_model=ResearchStarted, status_code=202)
def start_research(
    startup_id: int,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session),
):
    if session.get(Startup, startup_id) is None:
        raise HTTPException(status_code=404, detail="Startup profile not found")
    run = ResearchRun(startup_id=startup_id, status="queued", current_step="Queued")
    session.add(run)
    session.commit()
    session.refresh(run)
    session.add(
        ResearchEvent(
            research_run_id=run.id,
            stage="queued",
            severity="info",
            message="Research run queued. The background worker will start shortly.",
            created_at=utc_now(),
        )
    )
    session.commit()
    background_tasks.add_task(run_research, run.id)
    return ResearchStarted(run_id=run.id, status=run.status)


@router.get("/{run_id}", response_model=ResearchStatusRead)
def get_research_status(run_id: int, session: Session = Depends(get_session)):
    run = session.get(ResearchRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Research run not found")
    sources = session.exec(
        select(Source).where(Source.research_run_id == run_id).order_by(Source.retrieved_at.desc())
    ).all()
    events = session.exec(
        select(ResearchEvent)
        .where(ResearchEvent.research_run_id == run_id)
        .order_by(ResearchEvent.id.desc())
        .limit(100)
    ).all()
    return ResearchStatusRead(
        run_id=run.id,
        startup_id=run.startup_id,
        status=run.status,
        current_step=run.current_step,
        progress_step=run.progress_step,
        queries=json.loads(run.queries_json or "[]"),
        sources=[
            SourceRead(
                title=source.title,
                url=source.url,
                retrieved_at=source.retrieved_at,
                cache_hit=source.cache_hit,
                retrieval_status=source.retrieval_status,
            )
            for source in sources
        ],
        events=[
            ResearchEventRead(
                id=event.id,
                stage=event.stage,
                severity=event.severity,
                message=event.message,
                source_url=event.source_url,
                created_at=event.created_at,
            )
            for event in reversed(events)
        ],
        error_message=run.error_message,
    )
