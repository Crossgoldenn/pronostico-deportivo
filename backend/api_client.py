"""
Cliente para la API pública de TheSportsDB.
Docs: https://www.thesportsdb.com/documentation
"""
import os
import httpx
from typing import Optional

SPORTSDB_API_KEY = os.getenv("SPORTSDB_API_KEY", "123")
BASE_URL = f"https://www.thesportsdb.com/api/v1/json/{SPORTSDB_API_KEY}"

# Deportes soportados de forma explícita en la UI (TheSportsDB maneja más,
# pero limitamos a los más comunes y con buena cobertura de datos históricos).
SUPPORTED_SPORTS = [
    "Soccer",
    "Basketball",
    "American Football",
    "Ice Hockey",
    "Baseball",
    "Tennis",
]


class SportsDBError(Exception):
    """Error genérico al consultar TheSportsDB."""


class SportsDBClient:
    def __init__(self, timeout: float = 10.0):
        self._client = httpx.AsyncClient(base_url=BASE_URL, timeout=timeout)

    async def close(self):
        await self._client.aclose()

    async def _get(self, path: str, params: Optional[dict] = None) -> dict:
        try:
            resp = await self._client.get(path, params=params or {})
        except httpx.RequestError as exc:
            raise SportsDBError(f"Error de red al consultar TheSportsDB: {exc}") from exc

        if resp.status_code == 429:
            raise SportsDBError(
                "Se alcanzó el límite de peticiones de la API (rate limit). "
                "Espera un minuto e intenta de nuevo."
            )
        if resp.status_code != 200:
            raise SportsDBError(f"TheSportsDB respondió con error {resp.status_code}")

        try:
            return resp.json()
        except ValueError as exc:
            raise SportsDBError("Respuesta inválida (no es JSON) de TheSportsDB") from exc

    async def search_teams(self, name: str, sport: Optional[str] = None) -> list[dict]:
        """Busca equipos por nombre. Filtra por deporte si se indica."""
        data = await self._get("/searchteams.php", {"t": name})
        teams = data.get("teams") or []
        if sport:
            teams = [t for t in teams if (t.get("strSport") or "").lower() == sport.lower()]
        return teams

    async def get_next_events_for_team(self, team_id: str) -> list[dict]:
        """Próximos partidos de un equipo."""
        data = await self._get("/eventsnext.php", {"id": team_id})
        return data.get("events") or []

    async def get_last_events_for_team(self, team_id: str) -> list[dict]:
        """Últimos partidos (histórico reciente) de un equipo. El endpoint
        gratuito devuelve típicamente los últimos 5."""
        data = await self._get("/eventslast.php", {"id": team_id})
        return data.get("results") or []

    async def get_team_details(self, team_id: str) -> Optional[dict]:
        data = await self._get("/lookupteam.php", {"id": team_id})
        teams = data.get("teams") or []
        return teams[0] if teams else None
