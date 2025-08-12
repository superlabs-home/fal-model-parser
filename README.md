# Fal.ai Model Filter & Enricher

This project processes generative AI model metadata from [Fal.ai](https://fal.ai).  
It filters raw model data by key generation categories and enriches each model with structured settings.

## Features

- Fetches public model data from Fal.ai API
- Filters by generation categories:
  - `image-to-image`
  - `image-to-video`
  - `text-to-image`
  - `text-to-video`
- Adds predefined settings for each model based on its category
- Computes pricing and attaches `internal_cost` and `external_cost` for each model

## Project Structure

```text
fal_model_parser/
│
├── data/                       # Project data root
│   ├── raw/                    # Raw models downloaded from API
│   └── output/                 # Filtered/enriched models
├── scripts/
│   ├── download_models.py      # Download raw models list from Fal.ai API ("сирі моделі")
│   └── dump_internal_costs.py  # Dump internal_costs + model IDs to JSON for quick preview
├── fal_parser/                 # Core logic modules
│   ├── loader.py               # Load/filter/save helpers
│   ├── model_enricher.py       # Attach settings and costs
│   ├── settings_template.py    # Settings templates per category
│   ├── constants.py            # Cost rules and misc constants
│   └── price/                  # Default pricing parser
│       ├── __init__.py
│       ├── base.py             # Common parsing helpers (money, tiers, meta)
│       ├── main.py             # Router: picks image/video parser by category
│       ├── image.py            # Image internal cost parser
│       └── video.py            # Video internal cost parser
├── settings/
│   ├── config.py               # Paths to data/json files (DATA_DIR, RAW/OUTPUT, filenames)
│   └── logger.py               # Project logging setup
├── main.py                     # Run full pipeline: download -> filter -> add settings + internal/external cost -> write outputs
└── requirements.txt          # Dependencies

## Run the project

- __Full pipeline__: runs end-to-end and writes outputs to `data/output/`

```bash
python main.py
```

What it does:
- downloads raw models
- filters by supported categories
- adds settings and computes `internal_cost` and `external_cost`
- writes:
  - `data/output/filtered_models.json` — final enriched models

## Scripts

- __Download raw models__ (`scripts/download_models.py`): saves raw list to `data/raw/all_models_raw.json`.
- __Dump internal costs__ (`scripts/dump_internal_costs.py`): writes a compact JSON with model `id`, `pricingInfoOverride`, and computed `internal_cost` for quick review at `data/output/internal_costs.json`.
