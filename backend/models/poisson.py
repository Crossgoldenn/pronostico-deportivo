"""
Modelo de Poisson para estimar goles/puntos esperados y probabilidades de
mercados comunes (over/under, ambos anotan, marcador más probable).
"""
import math
from dataclasses import dataclass

LEAGUE_AVG_GOALS = 1.35  # promedio de goles por equipo por partido (aprox. fútbol)
MAX_GOALS_GRID = 6  # tope para el cálculo de matriz de marcadores


@dataclass
class GoalExpectation:
    home_expected: float
    away_expected: float


def _team_scoring_defense_rates(matches: list[dict], team_id: str) -> tuple[float, float]:
    """
    Calcula (promedio de goles anotados, promedio de goles recibidos) de un
    equipo a partir de su historial reciente.
    """
    scored, conceded, n = 0, 0, 0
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

        if str(team_id) == home_id:
            scored += home_score
            conceded += away_score
            n += 1
        elif str(team_id) == away_id:
            scored += away_score
            conceded += home_score
            n += 1

    if n == 0:
        return LEAGUE_AVG_GOALS, LEAGUE_AVG_GOALS

    return scored / n, conceded / n


def expected_goals(
    home_matches: list[dict],
    away_matches: list[dict],
    home_team_id: str,
    away_team_id: str,
) -> GoalExpectation:
    """
    Calcula goles esperados para el próximo partido usando fuerza de
    ataque/defensa relativa a la media de la liga (aproximación estándar
    de modelos Poisson para fútbol; aplicable de forma simplificada a
    otros deportes de bajo marcador).
    """
    home_scored_avg, home_conceded_avg = _team_scoring_defense_rates(home_matches, home_team_id)
    away_scored_avg, away_conceded_avg = _team_scoring_defense_rates(away_matches, away_team_id)

    home_attack_strength = home_scored_avg / LEAGUE_AVG_GOALS
    away_defense_weakness = away_conceded_avg / LEAGUE_AVG_GOALS
    away_attack_strength = away_scored_avg / LEAGUE_AVG_GOALS
    home_defense_weakness = home_conceded_avg / LEAGUE_AVG_GOALS

    home_expected = LEAGUE_AVG_GOALS * home_attack_strength * away_defense_weakness
    away_expected = LEAGUE_AVG_GOALS * away_attack_strength * home_defense_weakness

    # Evitar valores extremos por muestras muy pequeñas o datos incompletos.
    home_expected = min(max(home_expected, 0.2), 4.5)
    away_expected = min(max(away_expected, 0.2), 4.5)

    return GoalExpectation(home_expected=round(home_expected, 2), away_expected=round(away_expected, 2))


def _poisson_pmf(k: int, lam: float) -> float:
    return (lam ** k) * math.exp(-lam) / math.factorial(k)


def score_matrix(exp: GoalExpectation) -> list[list[float]]:
    """Matriz de probabilidad P(home=i, away=j) para i,j en [0, MAX_GOALS_GRID]."""
    matrix = []
    for i in range(MAX_GOALS_GRID + 1):
        row = []
        for j in range(MAX_GOALS_GRID + 1):
            p = _poisson_pmf(i, exp.home_expected) * _poisson_pmf(j, exp.away_expected)
            row.append(p)
        matrix.append(row)
    return matrix


def market_probabilities(exp: GoalExpectation) -> dict:
    """Deriva probabilidades de mercados comunes a partir de la matriz Poisson."""
    matrix = score_matrix(exp)

    over_25 = sum(
        matrix[i][j]
        for i in range(MAX_GOALS_GRID + 1)
        for j in range(MAX_GOALS_GRID + 1)
        if i + j > 2.5
    )
    btts = sum(
        matrix[i][j]
        for i in range(1, MAX_GOALS_GRID + 1)
        for j in range(1, MAX_GOALS_GRID + 1)
    )

    # Marcador más probable
    best_score, best_p = (0, 0), 0.0
    for i in range(MAX_GOALS_GRID + 1):
        for j in range(MAX_GOALS_GRID + 1):
            if matrix[i][j] > best_p:
                best_p = matrix[i][j]
                best_score = (i, j)

    return {
        "over_2_5_goals": round(over_25 * 100, 1),
        "under_2_5_goals": round((1 - over_25) * 100, 1),
        "both_teams_score": round(btts * 100, 1),
        "most_likely_score": f"{best_score[0]}-{best_score[1]}",
        "most_likely_score_prob": round(best_p * 100, 1),
    }
