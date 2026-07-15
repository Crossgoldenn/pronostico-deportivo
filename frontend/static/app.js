const sportSelect = document.getElementById("sport-select");
const teamInput = document.getElementById("team-input");
const teamResults = document.getElementById("team-results");
const predictBtn = document.getElementById("predict-btn");
const statusLine = document.getElementById("status-line");
const resultPanel = document.getElementById("result-panel");

let selectedTeamId = null;
let debounceTimer = null;

function setStatus(message, isError = false) {
  if (!message) {
    statusLine.hidden = true;
    return;
  }
  statusLine.hidden = false;
  statusLine.textContent = message;
  statusLine.classList.toggle("is-error", isError);
}

teamInput.addEventListener("input", () => {
  selectedTeamId = null;
  predictBtn.disabled = true;
  const query = teamInput.value.trim();

  clearTimeout(debounceTimer);
  if (query.length < 2) {
    teamResults.classList.remove("is-open");
    teamResults.innerHTML = "";
    return;
  }

  debounceTimer = setTimeout(() => searchTeams(query), 350);
});

async function searchTeams(query) {
  try {
    const sport = sportSelect.value;
    const res = await fetch(`/api/teams?q=${encodeURIComponent(query)}&sport=${encodeURIComponent(sport)}`);
    if (!res.ok) throw new Error("No se pudo buscar equipos");
    const teams = await res.json();

    if (teams.length === 0) {
      teamResults.innerHTML = `<div class="team-results__item">Sin resultados para "${query}"</div>`;
      teamResults.classList.add("is-open");
      return;
    }

    teamResults.innerHTML = teams
      .map(
        (t) => `<div class="team-results__item" data-id="${t.id}" data-name="${t.name}">
          <span>${t.name}</span><span>${t.sport}</span>
        </div>`
      )
      .join("");
    teamResults.classList.add("is-open");

    teamResults.querySelectorAll(".team-results__item[data-id]").forEach((el) => {
      el.addEventListener("click", () => {
        selectedTeamId = el.dataset.id;
        teamInput.value = el.dataset.name;
        teamResults.classList.remove("is-open");
        predictBtn.disabled = false;
      });
    });
  } catch (err) {
    setStatus(err.message, true);
  }
}

document.addEventListener("click", (e) => {
  if (!e.target.closest(".field--grow")) {
    teamResults.classList.remove("is-open");
  }
});

predictBtn.addEventListener("click", async () => {
  if (!selectedTeamId) return;
  resultPanel.hidden = true;
  predictBtn.disabled = true;
  setStatus("Calculando pronóstico (consultando historial y próximo partido)...");

  try {
    const res = await fetch(`/api/predict?team_id=${encodeURIComponent(selectedTeamId)}`);
    const data = await res.json();

    if (!res.ok) {
      throw new Error(data.detail || "Error al calcular el pronóstico");
    }

    renderResult(data);
    setStatus(null);
  } catch (err) {
    setStatus(err.message, true);
  } finally {
    predictBtn.disabled = false;
  }
});

function renderResult(data) {
  document.getElementById("home-name").textContent = data.home_team;
  document.getElementById("away-name").textContent = data.away_team;
  document.getElementById("match-date").textContent = data.event_date;
  document.getElementById("match-venue").textContent = data.venue || "";

  document.getElementById("best-pick-label").textContent = data.best_pick.label;
  document.getElementById("best-pick-prob").textContent = `${data.best_pick.probability}%`;
  document.getElementById("best-pick-fill").style.width = `${data.best_pick.probability}%`;

  const altList = document.getElementById("alt-picks-list");
  altList.innerHTML = data.alternative_picks
    .map((p) => `<li><span>${p.label}</span><span>${p.probability}%</span></li>`)
    .join("");

  document.getElementById("raw-markets-json").textContent = JSON.stringify(data.all_markets, null, 2);

  resultPanel.hidden = false;
}
