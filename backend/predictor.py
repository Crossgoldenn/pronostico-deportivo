"""
Orquesta la obtención de datos (TheSportsDB) y el cálculo de pronósticos
(ELO + Poisson), devolviendo un resultado estructurado con el mejor
pronóstico (mayor probabilidad) y alternativos.
"""
from dataclasses import dataclass, field

from backend.api_client import SportsDBClient, SportsDBError
from backend.models.elo import compute_team_elo, win_draw_loss_probabilities
from backend.models.poisson import expected_goals, market_probabilities

# Deportes donde el empate es posible como resultado final regular.
SPORTS_WITH_DRAW = {"soccer", "ice hockey"}


@dataclass
class PredictionPick:
    label: str
    probability: float


@dataclass
class PredictionResult:
    sport: str
    home_team: str
    away_team: str
    event_date: str
    venue: str | None
    home_matches_considered: int
    away_matches_considered: int
    best_pick: PredictionPick
    alternative_picks: list[PredictionPick] = field(default_factory=list)
    all_markets: dict = field(default_factory=dict)


class NoUpcomingMatchError(Exception):
    pass


class TeamNotFoundError(Exception):
    pass


async def build_prediction(client: SportsDBClient, team_id: str) -> PredictionResult:
    team_details = await client.get_team_details(team_id)
    if not team_details:
        raise TeamNotFoundError(f"No se encontró el equipo con id {team_id}")

    sport = (team_details.get("strSport") or "Soccer")

    next_events = await client.get_next_events_for_team(team_id)
    if not next_events:
        raise NoUpcomingMatchError(
            f"No se encontró un próximo partido programado para {team_details.get('strTeam')}"
        )

    next_match = next_events[0]
    home_id = next_match.get("idHomeTeam")
    away_id = next_match.get("idAwayTeam")
    home_name = next_match.get("strHomeTeam", "Local")
    away_name = next_match.get("strAwayTeam", "Visitante")

    home_history = await client.get_last_events_for_team(home_id)
    away_history = await client.get_last_events_for_team(away_id)

    # --- ELO ---
    home_elo = compute_team_elo(home_history, home_id)
    away_elo = compute_team_elo(away_history, away_id)

    draw_weight = 0.28 if sport.lower() in SPORTS_WITH_DRAW else 0.0
    wdl = win_draw_loss_probabilities(home_elo.rating, away_elo.rating, draw_weight=draw_weight)

    # --- Poisson ---
    exp_goals = expected_goals(home_history, away_history, home_id, away_id)
    markets = market_probabilities(exp_goals)

    # --- Armar catálogo de picks candidatos ---
    candidates: list[PredictionPick] = [
        PredictionPick(f"Gana {home_name}", wdl["home_win"]),
        PredictionPick(f"Gana {away_name}", wdl["away_win"]),
        PredictionPick("Más de 2.5 goles", markets["over_2_5_goals"]),
        PredictionPick("Menos de 2.5 goles", markets["under_2_5_goals"]),
        PredictionPick("Ambos equipos anotan", markets["both_teams_score"]),
        PredictionPick(
            f"Marcador más probable: {markets['most_likely_score']}",
            markets["most_likely_score_prob"],
        ),
    ]
    if draw_weight > 0:
        candidates.append(PredictionPick("Empate", wdl["draw"]))

    candidates.sort(key=lambda p: p.probability, reverse=True)
    best_pick = candidates[0]
    alternatives = candidates[1:4]

    return PredictionResult(
        sport=sport,
        home_team=home_name,
        away_team=away_name,
        event_date=next_match.get("dateEvent", "Fecha por confirmar"),
        venue=next_match.get("strVenue"),
        home_matches_considered=home_elo.matches_considered,
        away_matches_considered=away_elo.matches_considered,
        best_pick=best_pick,
        alternative_picks=alternatives,
        all_markets={
            "win_draw_loss": wdl,
            "expected_goals": {
                "home": exp_goals.home_expected,
                "away": exp_goals.away_expected,
            },
            **markets,
        },
    )
