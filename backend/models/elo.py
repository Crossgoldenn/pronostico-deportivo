"""
ELO simplificado, calculado "en frío" a partir del historial reciente de
cada equipo (no llevamos una base de datos persistente de ratings; se
recalcula con los últimos N partidos disponibles vía API).
"""
from dataclasses import dataclass

BASE_RATING = 1500.0
K_FACTOR = 32.0
HOME_ADVANTAGE = 60.0  # bonus de puntos ELO por jugar de local


@dataclass
class EloResult:
    rating: float
    matches_considered: int


def _expected_score(rating_a: float, rating_b: float) -> float:
    return 1.0 / (1.0 + 10 ** ((rating_b - rating_a) / 400.0))


def compute_team_elo(recent_matches: list[dict], team_id: str) -> EloResult:
    """
    Recalcula un rating ELO aproximado para un equipo a partir de su
    historial reciente (típicamente 5 partidos desde el endpoint gratuito).

    recent_matches: lista de eventos en formato TheSportsDB (eventslast.php),
    ordenados del más antiguo al más reciente idealmente. Cada evento debe
    tener idHomeTeam, idAwayTeam, intHomeScore, intAwayScore.
    """
    rating = BASE_RATING
    considered = 0

    # TheSportsDB normalmente devuelve del más reciente al más antiguo;
    # invertimos para procesar en orden cronológico.
    matches = list(reversed(recent_matches))

    for match in matches:
        home_id = str(match.get("idHomeTeam"))
        away_id = str(match.get("idAwayTeam"))
        home_score = match.get("intHomeScore")
        away_score = match.get("intAwayScore")

        if home_score is None or away_score is None:
            continue
        try:
            home_score = int(home_score)
            away_score = int(away_score)
        except (TypeError, ValueError):
            continue

        is_home = str(team_id) == home_id
        is_away = str(team_id) == away_id
        if not (is_home or is_away):
            continue

        # Rating "oponente" fijo en la base, ya que no tenemos su historial
        # aquí; esto es una aproximación intencional para mantenerlo simple.
        opponent_rating = BASE_RATING

        team_rating_for_calc = rating + (HOME_ADVANTAGE if is_home else 0)
        expected = _expected_score(team_rating_for_calc, opponent_rating)

        if home_score == away_score:
            actual = 0.5
        elif (is_home and home_score > away_score) or (is_away and away_score > home_score):
            actual = 1.0
        else:
            actual = 0.0

        rating = rating + K_FACTOR * (actual - expected)
        considered += 1

    return EloResult(rating=rating, matches_considered=considered)


def win_draw_loss_probabilities(
    home_elo: float, away_elo: float, draw_weight: float = 0.28
) -> dict:
    """
    Convierte ratings ELO de local y visitante en probabilidades de
    victoria local / empate / victoria visitante.

    draw_weight controla qué tan probable consideramos un empate en
    partidos parejos (0.28 es un valor razonable para fútbol; deportes sin
    empate, como básquet, deben pasar draw_weight=0.0).
    """
    home_rating = home_elo + HOME_ADVANTAGE
    p_home_raw = _expected_score(home_rating, away_elo)

    # p_home_raw es la probabilidad "sin empate" de que gane el local.
    # Reservamos una porción para el empate, proporcional a qué tan
    # parejo está el partido (cerca de 0.5 => partido más parejo => más
    # probable el empate).
    closeness = 1 - abs(p_home_raw - 0.5) * 2  # 1 = muy parejo, 0 = muy desigual
    p_draw = draw_weight * closeness

    remaining = 1 - p_draw
    p_home = p_home_raw * remaining
    p_away = (1 - p_home_raw) * remaining

    return {
        "home_win": round(p_home * 100, 1),
        "draw": round(p_draw * 100, 1),
        "away_win": round(p_away * 100, 1),
    }
