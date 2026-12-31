# Data Sources & Open-Data Licensing Guide — ZingSquad

**Product:** ZingSquad (consumer multi-sport fan engagement app — **Cricket + Football** launch)  
**Scope:** Open datasets, commercial-use compliance, attribution obligations, and canonical schema mapping into ZingSquad's `clubs`, `athletes`, `posts`, and `interactions` models.  
**Last Verified:** 2026-12-31

> [!IMPORTANT]
> This guide documents licensing terms reviewed from public sources as of December 2026. It is engineering/product guidance, **not legal advice**. Confirm trademark, publicity-rights, and final license compliance with legal counsel prior to commercial launch or paid data redistribution.

---

## 1. Executive Summary

ZingSquad launches with **zero scraped proprietary feeds** and **strict license tagging per ingested record**. Two open ecosystems safely power post-match v1 victory stats, club rosters, and entity graphs:

1. **Cricket:** **Cricsheet** (`ODC-BY` for JSON/YAML/CSV + registers; `CC BY 4.0` for XML) — commercial use allowed with attribution.
2. **Football (Soccer):** **OpenFootball** (`football.db` / `football.json`, `CC0 1.0`) — public domain, commercial use allowed, no attribution legally required.
3. **Cross-sport Entity Graph:** **Wikidata** structured data layer (`CC0 1.0`) — disambiguates clubs, venues, and athletes across languages.

**Hard exclusions for commercial v1:** Do **not** ingest **ESPNcricinfo** (proprietary ToS, anti-scraping) or ship **StatsBomb Open Data** in a commercial product (non-commercial user agreement without a paid Hudl/StatsBomb license).

---

## 2. License Matrix (Commercial OK vs. Attribution vs. Restricted)

| Source | Sport / Domain | Format(s) | Exact License | Commercial Use | Attribution Required | ZingSquad v1 Role |
| --- | --- | --- | --- | :---: | :---: | --- |
| **OpenFootball** (`football.db` / `football.json`) | Football (EPL, EFL tiers, La Liga, Bundesliga, Serie A, Ligue 1, UCL, World Cup, Euro, Copa América) | JSON, `Football.TXT`, SQL | **CC0 1.0 Universal** (Public Domain) | **Yes** | No *(courtesy recommended)* | Primary post-match football fixtures, clubs, and final/halftime scores |
| **Wikidata** *(structured data only)* | Multi-sport entity graph (clubs, athletes, venues, leagues, aliases) | JSON/RDF dumps, SPARQL | **CC0 1.0 Universal** (Public Domain) | **Yes** | No *(courtesy recommended)* | Entity resolution (`Q`-IDs), multilingual labels, league/club links |
| **Synthetic Generator** (`scripts/generate_sample_data.py`) | Cricket + Football fictional fixtures, clubs, athletes, interactions | JSONL | **Project MIT** | **Yes** | No | CI, unit tests, open-source demos, trademark-free local dev |
| **Cricsheet** (`cricsheet.org`) | Cricket (Test, ODI, T20, IT20, IPL & major domestic leagues; men's & women's) | JSON, YAML, CSV, People/Venue Registers | **ODC-BY** (Open Data Commons Attribution) | **Yes** | **Yes** *(keep `LICENSE.txt` notices; no implied endorsement)* | Primary post-match cricket matches, ball-by-ball stats, players, venues |
| **Cricsheet** *(XML downloads)* | Cricket (same coverage as above) | XML | **CC BY 4.0** | **Yes** | **Yes** *(no implied endorsement)* | Alternate format if XML ingestion is ever needed *(prefer JSON)* |
| **Wikimedia Commons** *(individual media files only)* | Photos, stadium images, selected graphics | JPEG, PNG, SVG | **Per-file** (often CC BY-SA 4.0, CC BY, or Public Domain) | **Conditional** | **Yes** *(+ ShareAlike if CC BY-SA)* | Only after per-file license & publicity-rights verification *(not auto-ingested in v1)* |
| **StatsBomb Open Data** (`hudl/open-data`) | Football (selected competitions, detailed event-level passes/shots/xG) | JSON (`competitions.json`, `matches/`, `events/`) | **Custom StatsBomb Public Data User Agreement** (`LICENSE.pdf`) | **No** *(requires paid Hudl/StatsBomb license)* | **Yes** *(text `"Data Source: StatsBomb"` + official logo)* | **Restricted:** Offline R&D / non-commercial analytics prototype **only**; never ship in commercial app |
| **ESPNcricinfo** (live scores, commentary, StatsGuru) | Cricket | Proprietary web/HTML | **Proprietary ToS** (JioStar / Disney / Reliance) | **No** | N/A | **Prohibited:** Do not scrape, mirror, or redistribute (including via Wikimedia) |
| **Wikipedia article text** *(linked via Wikidata)* | Multi-sport bios/summaries | Wikitext / HTML | **CC BY-SA 4.0** | Conditional | Yes + ShareAlike | Excluded in v1 (avoid ShareAlike obligations on generated post copy) |
| **MovieLens / MIND** *(legacy ML benchmarks)* | Movies / News | CSV / TSV | Custom academic / MSR non-commercial | **No** | Yes | **Prohibited:** Retained here only as legacy exclusion record |

### Detailed Compliance Notes

#### 2.1 Cricsheet (`cricsheet.org`)
- **Permitted:** Copying, adapting, transforming, and building commercial products/services from the data.
- **Required:** Credit **Cricsheet** publicly wherever match-derived stats appear (e.g., `"Data: Cricsheet (ODC-BY)"` on victory-stat cards or the app's Data Attribution screen), keep original license notices intact (`LICENSE.txt` inside downloaded archives), and do **not** imply Cricsheet endorses ZingSquad.
- **Schema caveat:** Cricsheet is **post-match / batch** data, not a sub-second live ball-by-ball streaming API.

#### 2.2 OpenFootball (`football.db` / `football.json`)
- **Permitted:** Unrestricted commercial and non-commercial use under **CC0 1.0**; no API keys or rate-limit walls when consumed from versioned snapshots.
- **Coverage boundary:** Exclusively **association football (soccer)**. It does **not** cover cricket or the IPL.
- **Data caveat:** Community-maintained fixtures/scores; always validate schema completeness (missing `ht` or `time` fields) and pin snapshot commit SHAs for reproducible builds.

#### 2.3 Wikidata vs. Wikimedia Commons (Critical Distinction)
- **Wikidata structured layer (`CC0 1.0`):** Statements, property-value pairs, qualifiers, references, labels, aliases, and sitelinks are public domain.
- **Linked media is NOT CC0:** Images linked via Wikidata reside on **Wikimedia Commons** and carry individual licenses (`CC BY-SA`, `CC BY`, PD). Discussion/talk pages and connected Wikipedia text are `CC BY-SA`. Never treat a Wikidata image URL as CC0 without checking its individual Commons license page.

#### 2.4 StatsBomb Open Data (`hudl/open-data`)
- **Non-commercial restriction:** The `LICENSE.pdf` public user agreement permits free public use for research, personal portfolios, education, and analytics exploration — **not** commercial products, paid scouting tools, or monetized redistribution.
- **Attribution rule:** Public non-commercial analyses must state **Data Source: StatsBomb** and include StatsBomb's official logo where applicable (standard text citation accepted in strictly text-only academic papers).
- **Upgrade path:** If ZingSquad later wants event-level football metrics (xG, passing networks, progressive carries) in production, it must sign a **commercial Hudl/StatsBomb enterprise license** or swap to another licensed commercial football feed.

#### 2.5 ESPNcricinfo Caution
- ESPNcricinfo explicitly protects live scorecards, editorial commentary, and *StatsGuru* compilations under copyright, database rights, and Terms of Service prohibiting automated scraping/harvesting for commercial or unauthorized redistribution.
- **Do not launder scraped data:** Copying StatsGuru tables or commentary into Wikimedia Commons or internal datasets violates both ESPNcricinfo's ToS and Wikimedia Commons' free-culture policy.

#### 2.6 Trademarks, Club Crests, and Publicity Rights
Open factual match statistics (`CC0` / `ODC-BY`) **do not** grant rights to:
- Official club crests, league logos, trophy marks, or kit designs (trademark law).
- Athlete photographs, signatures, or commercial endorsement implications (publicity/image rights).

In open-source repositories, tests, and demos, ZingSquad uses **trademark-free synthetic IDs and generic names** (e.g., `cricket_mumbai_strikers`, `football_london_reds`, `athlete_c01`, `athlete_f01`).

---

## 3. Source Schemas (Verified Structures)

### 3.1 Cricsheet JSON (Cricket — ODC-BY)
Root object keys: `meta`, `info`, `innings`.
- `meta`: `{ data_version, created, revision }`
- `info`: `{ balls_per_over, city, venue, dates[], event{name, match_number, stage}, gender, match_type, teams[2], players{team: []}, registry{people{name: hash}}, outcome{winner, by{runs|wickets}}, toss{winner, decision} }`
- `innings[]`: `{ team, target?, powerplays?, super_over?, overs[{ over, deliveries[{ batter, bowler, non_striker, runs{batter, extras, total}, extras?, wickets?[] }] }] }`

### 3.2 OpenFootball `football.json` (Football — CC0 1.0)
Root object keys: `name`, `matches[]`.
- `name`: League/season string (e.g., `"English Premier League 2022/23"`)
- `matches[]`: `{ round, date ("YYYY-MM-DD"), time? ("HH:MM"), team1, team2, score{ ht?: [int, int], ft: [int, int] } }`

### 3.3 StatsBomb Open Data *(Reference Only — Non-Commercial)*
- `competitions.json`: `competition_id`, `season_id`, competition/season metadata
- `matches/<competition_id>/<season_id>.json`: `match_id`, date, home/away teams, managers, final scores
- `events/<match_id>.json`: Event-by-event log (passes, shots, fouls, xG)

---

## 4. Concrete Schema Mapping → ZingSquad Domain Models

ZingSquad unifies Cricket and Football into four core entities aligned with the `recommendation-api` consumer v1 domain model (`clubs`, `athletes`, `posts`, `interactions`).

### 4.1 Entity Mapping Table

| ZingSquad Field | Type / Constraint | Cricket Source (Cricsheet JSON) | Football Source (OpenFootball JSON) | Entity Enrichment (Wikidata CC0) |
| --- | --- | --- | --- | --- |
| **`clubs.club_id`** | `str` (slug, stable) | `"cricket_" + slug(info.teams[i])` | `"football_" + slug(team1\|team2)` | Optional canonical map via `Q`-ID |
| **`clubs.sport`** | `"cricket" \| "football"` | `"cricket"` | `"football"` | Sport claim (`P641`) |
| **`clubs.name`** | `str` | `info.teams[i]` | `team1` / `team2` | Multilingual `labels` / `aliases` |
| **`clubs.external_refs`** | `dict[str, str]` | `{"cricsheet_team": name}` | `{"openfootball_team": name}` | `{"wikidata_qid": "Q..."}` |
| **`clubs.follower_count`** | `int >= 0` | First-party ZingSquad state | First-party ZingSquad state | — |
| **`clubs.source_license`** | `str` | `"ODC-BY"` | `"CC0-1.0"` | `"CC0-1.0"` |
| **`athletes.athlete_id`** | `str` | `"cricsheet_" + info.registry.people[name]` | `[NEED: player-level CC0 source]` *(StatsBomb restricted; use synthetic IDs in v1)* | `{"wikidata_qid": "Q..."}` *(roster/bio facts only)* |
| **`athletes.sport`** | `"cricket" \| "football"` | `"cricket"` | `"football"` | `P641` |
| **`athletes.club_id`** | `str` (FK → `clubs`) | Team key in `info.players` | Club membership (`P54`) | `P54` (member of sports team) |
| **`athletes.display_name`** | `str` | Player name key in `info.players` | Label from Wikidata CC0 | `labels.en` |
| **`athletes.role`** | `str` | Derived (`batter`/`bowler`/`all_rounder` from `deliveries[]`) | Position claim (`P413`) if available | `P413` |
| **`posts.post_id`** | `str` | Deterministic hash of match + summary type | Deterministic hash of match + round + teams | — |
| **`posts.author_id`** | `str` | `"system_stats_bot"` or fan `user_id` | `"system_stats_bot"` or fan `user_id` | — |
| **`posts.club_id`** | `str` (FK → `clubs`) | Winning team (`info.outcome.winner`) | Winning team from `score.ft` (or `team1` on draw) | — |
| **`posts.sport`** | `"cricket" \| "football"` | `"cricket"` | `"football"` | — |
| **`posts.headline`** | `str` | Generated from `outcome` + `event.name` | Generated from `team1`, `team2`, `score.ft`, `round` | — |
| **`posts.stats`** | `dict[str, str\|int\|float]` *(≤10 scalar entries)* | `match_type`, `winner`, `margin_runs`/`margin_wickets`, `total_runs`, `wickets_lost`, `overs_played`, `top_batter_runs`, `venue` | `competition`, `round`, `match_date`, `home_goals`, `away_goals`, `ht_home_goals`, `ht_away_goals`, `goal_diff`, `result` | — |
| **`posts.tags`** | `list[str]` | `[sport, match_type, event_slug, venue_slug]` | `[sport, competition_slug, round_slug, "victory_stat"]` | — |
| **`posts.attribution`** | `str \| null` | `"Data: Cricsheet (ODC-BY)"` *(mandatory)* | `"Data: OpenFootball (CC0 1.0)"` *(optional courtesy)* | `"Entity refs: Wikidata (CC0 1.0)"` *(optional)* |
| **`posts.like_count`** | `int >= 0` | First-party ZingSquad state | First-party ZingSquad state | — |
| **`interactions.user_id`** | `str` | First-party ZingSquad fan ID | First-party ZingSquad fan ID | — |
| **`interactions.target_id`** | `str` | `post_id` / `club_id` / `athlete_id` | `post_id` / `club_id` / `athlete_id` | — |
| **`interactions.interaction_type`** | `enum` | `view \| like \| share \| follow_club \| follow_athlete` | `view \| like \| share \| follow_club \| follow_athlete` | — |
| **`interactions.sport`** | `"cricket" \| "football"` | `"cricket"` | `"football"` | — |
| **`interactions.created_at`** | `ISO-8601 UTC` | Event timestamp | Event timestamp | — |

### 4.2 Example Transformed Victory-Stat Posts (Illustrative, Generic Names)

**Cricket (`posts` record mapped from Cricsheet JSON):**

```json
{
  "post_id": "cr_demo_2026_001",
  "author_id": "system_stats_bot",
  "club_id": "cricket_mumbai_strikers",
  "sport": "cricket",
  "headline": "Mumbai Strikers win T20 thriller by 18 runs",
  "stats": {
    "match_type": "T20",
    "match_date": "2026-04-12",
    "margin_runs": 18,
    "innings1_runs": 186,
    "innings1_wickets": 6,
    "innings2_runs": 168,
    "innings2_wickets": 8,
    "top_batter_runs": 74,
    "top_bowler_wickets": 3,
    "venue": "Central Arena"
  },
  "tags": ["cricket", "t20", "victory_stat"],
  "attribution": "Data: Cricsheet (ODC-BY)",
  "like_count": 0
}
```

**Football (`posts` record mapped from OpenFootball `football.json`):**

```json
{
  "post_id": "fb_demo_2026_001",
  "author_id": "system_stats_bot",
  "club_id": "football_london_reds",
  "sport": "football",
  "headline": "London Reds take Matchday 1 away win (2-0)",
  "stats": {
    "round": "Matchday 1",
    "match_date": "2026-08-15",
    "home_goals": 0,
    "away_goals": 2,
    "ht_home_goals": 0,
    "ht_away_goals": 1,
    "goal_diff": 2,
    "result": "away_win"
  },
  "tags": ["football", "matchday_1", "victory_stat"],
  "attribution": "Data: OpenFootball (CC0 1.0)",
  "like_count": 0
}
```

*Note: All club names above are trademark-free illustrative placeholders matching ZingSquad's synthetic demo convention. Production stats pipelines must preserve `attribution` whenever `source_license` is `ODC-BY` or `CC BY 4.0`.*

---

## 5. Ingestion Guardrails & Operational Rules

1. **No live scraping:** Ingestion accepts only pinned archive downloads (Cricsheet zip, OpenFootball GitHub release/commit SHA, Wikidata dump subset) or explicitly licensed commercial APIs.
2. **Bounded memory & batching:** Process Cricsheet match JSON files as a stream (one match file in memory at a time); cap HTTP client timeouts (≤30s) and ZingSquad API `stats` payloads at **≤10 scalar entries** per post.
3. **Immutable provenance tag:** Every automated post persists `source_id`, `source_license`, and `attribution` so UI clients always render required ODC-BY / CC BY 4.0 notices automatically.
4. **Reproducible snapshots:** Record archive SHA-256 checksum and dataset `meta.data_version` / commit SHA in ETL logs.

---

## 6. Open Questions & Gaps

1. **Live match-day data gap:** Neither Cricsheet nor OpenFootball provides real-time sub-minute live scores/commentary. Decide whether v1 launches strictly as a **post-match victory-stat + fan-club community** or budgets for a licensed live-score feed (e.g., API-Football / Sportradar / CricketData) in v1.1+.
2. **Football player-level stats:** OpenFootball covers fixtures and final/halftime scores only — **not** goalscorers, assists, shots, or xG. Options: (a) rely on fan-submitted victory stats + club-level OpenFootball cards in v1, or (b) license a commercial football stats API (e.g., Hudl/StatsBomb commercial tier) once revenue validates cost.
3. **Wikidata roster freshness:** Club transfers lag on Wikidata; validate accuracy before automating `athletes.club_id` syncs.
4. **Legal review of real club/player names:** Confirm fair-use / nominative-use boundaries for displaying real club/athlete names in text stats across target launch jurisdictions (India, UK, EU, US) while excluding trademarks/logos.
