from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.models.database import get_session
from app.models.schemas import StartupCreate, StartupRead
from app.models.tables import ResearchRun, Startup

router = APIRouter(prefix="/api/startups", tags=["startups"])


@router.post("", response_model=StartupRead, status_code=201)
def create_startup(payload: StartupCreate, session: Session = Depends(get_session)):
    fields = payload.model_dump()
    if fields.get("website_url") is not None:
        fields["website_url"] = str(fields["website_url"])
    startup = Startup(**fields)
    session.add(startup)
    session.commit()
    session.refresh(startup)
    return startup


@router.get("", response_model=list[StartupRead])
def list_startups(session: Session = Depends(get_session)):
    return session.exec(select(Startup).order_by(Startup.created_at.desc())).all()


@router.get("/{startup_id}", response_model=StartupRead)
def get_startup(startup_id: int, session: Session = Depends(get_session)):
    startup = session.get(Startup, startup_id)
    if startup is None:
        raise HTTPException(status_code=404, detail="Startup profile not found")
    return startup


@router.get("/{startup_id}/research-runs")
def list_startup_runs(startup_id: int, session: Session = Depends(get_session)):
    if session.get(Startup, startup_id) is None:
        raise HTTPException(status_code=404, detail="Startup profile not found")
    runs = session.exec(
        select(ResearchRun)
        .where(ResearchRun.startup_id == startup_id)
        .order_by(ResearchRun.created_at.desc())
    ).all()
    return [
        {
            "run_id": run.id,
            "status": run.status,
            "current_step": run.current_step,
            "created_at": run.created_at,
        }
        for run in runs
    ]
