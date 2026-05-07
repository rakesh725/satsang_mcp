# Satsang MCP Server

An MCP server that finds **satsang centers** — Hindu temples (mandirs), yoga ashrams, and centers run by Indian spiritual organizations — near any location, powered by the Google Places API.

## Tools

| Tool | Description |
|------|-------------|
| `search_satsang_centers` | Find centers by location, radius, type, and optional keyword |
| `get_center_details` | Full details (hours, reviews, photos) for one center by Google Place ID |
| `list_center_types` | List all supported center category filters |

### `search_satsang_centers` parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `location` | string | required | Address, city/state, zip, or `"lat,lng"` |
| `radius_miles` | float | 10 | Search radius (max 50) |
| `center_type` | string | `"all"` | Category filter (see below) |
| `open_now` | bool | null | Only return currently open centers |
| `keyword` | string | null | Extra keyword — guru name, org, or feature |
| `max_results` | int | 10 | Max results returned (1–20) |

### Supported `center_type` values

| Value | Covers |
|-------|--------|
| `all` | Any Hindu temple, mandir, yoga ashram, or spiritual center |
| `hindu_temple` | Generic Hindu temples and mandirs |
| `iskcon` | ISKCON / Hare Krishna temples |
| `swaminarayan` | BAPS Swaminarayan temples |
| `yoga_ashram` | Yoga centers, ashrams, meditation centers |
| `vedanta` | Vedanta Society / Ramakrishna Mission |
| `chinmaya` | Chinmaya Mission centers |
| `art_of_living` | Art of Living / Sri Sri Ravi Shankar centers |
| `sai_baba` | Shirdi Sai Baba and Sathya Sai centers |
| `jain` | Jain temples |

## Setup

### 1. Get a Google API key

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a project and enable these APIs:
   - **Places API (New)**
   - **Geocoding API**
3. Create an API key under **APIs & Services → Credentials**

### 2. Install

```bash
pip install -e .
```

### 3. Configure

```bash
cp .env.example .env
# Edit .env and set GOOGLE_PLACES_API_KEY=your_key_here
```

### 4. Run

```bash
# stdio mode (for MCP clients)
satsang-mcp

# or directly
python -m satsang_mcp.server
```

## Add to Claude Code

Add this block to your `~/.claude.json` MCP servers config:

```json
{
  "mcpServers": {
    "satsang": {
      "command": "satsang-mcp",
      "env": {
        "GOOGLE_PLACES_API_KEY": "your_key_here"
      }
    }
  }
}
```

Or if running from source:

```json
{
  "mcpServers": {
    "satsang": {
      "command": "python",
      "args": ["-m", "satsang_mcp.server"],
      "cwd": "/path/to/satsang_mcp",
      "env": {
        "GOOGLE_PLACES_API_KEY": "your_key_here"
      }
    }
  }
}
```

## Example queries

```
# All centers near Chicago
search_satsang_centers(location="Chicago, IL")

# ISKCON temples within 5 miles, currently open
search_satsang_centers(location="New York, NY", radius_miles=5, center_type="iskcon", open_now=true)

# Swaminarayan temples near a zip code
search_satsang_centers(location="10001", center_type="swaminarayan", radius_miles=20)

# Yoga ashrams with meditation classes
search_satsang_centers(location="San Francisco, CA", center_type="yoga_ashram", keyword="meditation classes")

# Full details for a specific place
get_center_details(place_id="ChIJ...")
```

## Development

```bash
pip install -e .
pip install pytest pytest-asyncio
pytest tests/
```

## Architecture

```
src/satsang_mcp/
├── server.py         # FastMCP server — tool definitions
├── places_client.py  # Google Places API v1 + Geocoding API client
└── models.py         # Pydantic models and center-type keyword mappings
```

The server uses **Google Places API v1** (`places.googleapis.com`) for structured place data and the **Geocoding API** to resolve human-readable locations to coordinates. All HTTP calls are async via `httpx`.
