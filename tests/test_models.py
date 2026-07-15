"""
Pruebas unitarias de los modelos ELO y Poisson usando datos simulados
(no requieren red ni la API real).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.models.elo import compute_team_elo, win_draw_loss_probabilities
from backend.models.poisson import expected_goals, market_probabilities


def fake_match(home_id, away_id, home_score, away_score):
    return {
        "idHomeTeam": home_id,
        "idAwayTeam": away_id,
        "intHomeScore": str(home_score),
        "intAwayScore": str(away_score),
    }


def test_elo_rewards_wins():
    matches = [
        fake_match("1", "2", 3, 0),
        fake_match("3", "1", 0, 2),
        fake_match("1", "4", 1, 1),
    ]
    result = compute_team_elo(matches, "1")
    assert result.matches_considered == 3
    assert result.rating > 1500  # el equipo 1 ganó más de lo que perdió/empató


def test_win_draw_loss_sums_to_100():
    probs = win_draw_loss_probabilities(1550, 1480, draw_weight=0.28)
    total = probs["home_win"] + probs["draw"] + probs["away_win"]
    assert abs(total - 100.0) < 0.5


def test_expected_goals_reasonable_range():
    home_matches = [fake_match("1", "9", 2, 1), fake_match("1", "8", 3, 0)]
    away_matches = [fake_match("2", "9", 1, 1), fake_match("7", "2", 0, 2)]
    exp = expected_goals(home_matches, away_matches, "1", "2")
    assert 0 < exp.home_expected < 5
    assert 0 < exp.away_expected < 5


def test_market_probabilities_output_shape():
    home_matches = [fake_match("1", "9", 2, 1)]
    away_matches = [fake_match("2", "9", 1, 1)]
    exp = expected_goals(home_matches, away_matches, "1", "2")
    markets = market_probabilities(exp)
    assert "most_likely_score" in markets
    assert 0 <= markets["over_2_5_goals"] <= 100
    assert 0 <= markets["both_teams_score"] <= 100
