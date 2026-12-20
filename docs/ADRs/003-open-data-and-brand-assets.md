# ADR 003: Open-Data Pivot & Original Brand Assets

- **Status:** Accepted
- **Date:** 2026-12-20

## Context

Official contest rules for the legacy hackathon dataset (Section 10) prohibit commercial use, resale, redistribution, and derivative works, and require deleting copies after the event. The repository also still carried a stray league logo asset and referenced the legacy Cloud Function URL in `apps/android/app/build.gradle.kts` and `notebooks/content_recommendation.ipynb`.

## Decision

1. **Remove all restricted hackathon and legacy cloud references:**
   - Replaced legacy GCS bucket names and Cloud Function deployment snippets in `notebooks/content_recommendation.ipynb` with a self-contained open-data walkthrough.
   - Replaced the legacy `BuildConfig.RECOMMENDATION_API_URL` default with the neutral placeholder `https://api.example.com/v1/recommendations`.
   - Replaced named athlete placeholders in `recommender.py` sample data with neutral IDs (`player_01`, `player_02`, `player_03`).
2. **Add synthetic data generator (`scripts/generate_sample_data.py`):** Enables deterministic local testing and demos without third-party restricted datasets.
3. **Replace legacy logo with original trademark-free assets:**
   - Added an original adaptive vector launcher icon (`ic_launcher_background.xml`, `ic_launcher_foreground.xml`, `ic_launcher_round.xml`) supporting Android themed/monochrome icons.
   - Added an original generated brand mark in `docs/assets/`.

## Consequences

- **Positive:** Zero restricted dataset references, zero copyrighted logo assets, runnable local demo pipeline out of the box, and clear legal runway toward any sport vertical.
- **Commercial data guidance:** Use first-party app events, Retrosheet (with required attribution) / Chadwick Register (ODC-By) for baseball, or licensed commercial feeds before launching paid tiers.
