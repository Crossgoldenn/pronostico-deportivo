# ⚽ Pronóstico Deportivo

Aplicación web que, dado un deporte y un equipo, busca su **próximo partido**
y calcula un **pronóstico estadístico** (con probabilidades) usando un
modelo combinado de **ELO** (fuerza relativa por forma reciente) y
**Poisson** (distribución de goles esperados).

Los datos se obtienen de la API pública y gratuita de
[TheSportsDB](https://www.thesportsdb.com/free_sports_api).

> ⚠️ **Importante:** los porcentajes son estimaciones estadísticas basadas en
> resultados recientes. No son garantía de resultado ni asesoría de apuestas.

## Stack

- **Backend:** FastAPI + httpx (async)
- **Frontend:** HTML + CSS + JS vanilla, servido por el propio backend
- **Modelo:** ELO simplificado + Poisson (distribución de goles)
- **Fuente de datos:** TheSportsDB API (key demo `123` por defecto)

## Estructura del proyecto

```
pronostico-deportivo/
├── backend/
│   ├── main.py              # FastAPI app + rutas
│   ├── api_client.py        # Cliente de TheSportsDB
│   ├── predictor.py         # Orquesta ELO + Poisson
│   ├── schemas.py           # Modelos Pydantic
│   └── models/
│       ├── elo.py
│       └── poisson.py
├── frontend/
│   ├── templates/index.html
│   └── static/ (style.css, app.js)
├── tests/
│   └── test_models.py       # Pruebas de la lógica de predicción (sin red)
├── requirements.txt
├── render.yaml               # Config de despliegue en Render
├── .env.example
└── .gitignore
```

## Instalación y ejecución local

### 1. Clonar y crear entorno virtual

```bash
git clone https://github.com/TU_USUARIO/pronostico-deportivo.git
cd pronostico-deportivo
python3 -m venv venv
source venv/bin/activate       # En Windows: venv\Scripts\activate
```

### 2. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 3. Configurar variables de entorno

```bash
cp .env.example .env
```

Por defecto usa la API key demo `123` de TheSportsDB, suficiente para
desarrollo y pruebas. Si más adelante quieres tu propia key gratuita,
regístrate en https://www.thesportsdb.com/free_sports_api y reemplázala
en `.env`.

### 4. Correr el servidor

```bash
uvicorn backend.main:app --reload
```

Abre tu navegador en **http://localhost:8000**

### 5. Correr las pruebas

```bash
pytest tests/
```

## Uso

1. Selecciona un deporte en el desplegable.
2. Escribe el nombre (o parte del nombre) del equipo — aparecerán
   sugerencias con autocompletado.
3. Selecciona el equipo de la lista.
4. Haz clic en **"Ver pronóstico"**.
5. La app mostrará:
   - El próximo partido programado (rival, fecha, sede).
   - El **mejor pronóstico** (mayor probabilidad calculada).
   - 3 pronósticos alternativos.
   - Un panel expandible con todos los mercados calculados en crudo (JSON).

## Cómo funciona el modelo (resumen)

1. Se busca el equipo por nombre vía `/searchteams.php`.
2. Se obtiene su próximo partido vía `/eventsnext.php`.
3. Se obtienen los últimos partidos de ambos equipos vía `/eventslast.php`
   (la API gratuita retorna típicamente los últimos 5).
4. **ELO:** se recalcula un rating aproximado por equipo a partir de ese
   historial (con bono de localía).
5. **Poisson:** se calculan goles esperados a partir del promedio de
   anotación/recepción de cada equipo, ajustados contra el promedio de la
   liga, y se deriva una matriz de probabilidad de marcadores.
6. Se generan candidatos (gana local/visitante/empate, over/under 2.5,
   ambos anotan, marcador exacto más probable) y se elige el de **mayor
   probabilidad** como pronóstico principal.

## Despliegue en Render

Este repo incluye `render.yaml` listo para despliegue automático:

1. Sube el proyecto a GitHub (ver sección siguiente).
2. En [Render](https://render.com), selecciona **New > Blueprint** y
   conecta tu repositorio.
3. Render detectará `render.yaml` y desplegará el servicio automáticamente.
4. (Opcional) Ajusta la variable `SPORTSDB_API_KEY` en el dashboard de
   Render si luego usas tu propia key.

## Subir el proyecto a GitHub

```bash
git init
git add .
git commit -m "Primera versión: app de pronóstico deportivo"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/pronostico-deportivo.git
git push -u origin main
```

## Limitaciones conocidas

- La API gratuita de TheSportsDB tiene un límite de **30 peticiones por
  minuto** y, en algunos endpoints, restringe resultados de búsqueda.
- El historial usado para ELO/Poisson se limita a los últimos partidos
  disponibles vía el endpoint gratuito (normalmente 5), por lo que el
  modelo es una aproximación y mejora con más datos (key premium o
  fuente de datos adicional).
- La cobertura de equipos/ligas depende de lo que TheSportsDB tenga
  indexado para cada deporte.

## Próximas mejoras posibles

- Cache local (SQLite) para no recalcular ELO desde cero en cada consulta.
- Autocompletado con debounce ya incluido; se puede añadir caché de
  búsquedas frecuentes.
- Soporte de más mercados (hándicap, tarjetas, córners si el deporte
  lo permite).
- Historial más profundo combinando múltiples fuentes de datos.
