from pydantic import BaseModel


class TeamOut(BaseModel):
    id: str
    name: str
    sport: str
    badge: str | None = None


class PickOut(BaseModel):
    label: str
    probability: float


class PredictionOut(BaseModel):
    sport: str
    home_team: str
    away_team: str
    event_date: str
    venue: str | None
    home_matches_considered: int
    away_matches_considered: int
    best_pick: PickOut
    alternative_picks: list[PickOut]
    all_markets: dict


class ErrorOut(BaseModel):
    detail: str
