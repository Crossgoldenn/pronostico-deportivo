from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from backend.api_client import SUPPORTED_SPORTS, SportsDBClient, SportsDBError
from backend.predictor import NoUpcomingMatchError, TeamNotFoundError, build_prediction
from backend.schemas import PickOut, PredictionOut, TeamOut

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "frontend" / "templates"))

app = FastAPI(title="Pronóstico Deportivo", version="1.0.0")
app.mount(
    "/static",
    StaticFiles(directory=str(BASE_DIR / "frontend" / "static")),
    name="static",
)

sports_client = SportsDBClient()


@app.on_event("shutdown")
async def shutdown_event():
    await sports_client.close()


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(
        "index.html", {"request": request, "sports": SUPPORTED_SPORTS}
    )


@app.get("/api/sports")
async def list_sports():
    return {"sports": SUPPORTED_SPORTS}


@app.get("/api/teams", response_model=list[TeamOut])
async def search_teams(
    q: str = Query(..., min_length=2, description="Nombre (o parte) del equipo"),
    sport: str | None = Query(None, description="Filtrar por deporte"),
):
    try:
        teams = await sports_client.search_teams(q, sport=sport)
    except SportsDBError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return [
        TeamOut(
            id=t.get("idTeam"),
            name=t.get("strTeam"),
            sport=t.get("strSport", "N/D"),
            badge=t.get("strTeamBadge"),
        )
        for t in teams
        if t.get("idTeam") and t.get("strTeam")
    ]


@app.get("/api/predict", response_model=PredictionOut)
async def predict(team_id: str = Query(..., description="ID de equipo de TheSportsDB")):
    try:
        result = await build_prediction(sports_client, team_id)
    except TeamNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except NoUpcomingMatchError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except SportsDBError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return PredictionOut(
        sport=result.sport,
        home_team=result.home_team,
        away_team=result.away_team,
        event_date=result.event_date,
        venue=result.venue,
        home_matches_considered=result.home_matches_considered,
        away_matches_considered=result.away_matches_considered,
        best_pick=PickOut(label=result.best_pick.label, probability=result.best_pick.probability),
        alternative_picks=[
            PickOut(label=p.label, probability=p.probability) for p in result.alternative_picks
        ],
        all_markets=result.all_markets,
    )
