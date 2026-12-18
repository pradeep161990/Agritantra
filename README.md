# AgriTantra Content OS

A local-first Streamlit operating system for planning, producing, measuring and improving AgriTantra's one-year organic social-media programme.

## Included

- 52-week seeded content plan
- Cross-platform follower dashboard
- Editable production pipeline
- Weekly production-pack generator
- Metrics snapshots for YouTube, Instagram, Facebook and LinkedIn
- Monthly ₹5,000 budget tracker
- Configurable Google Drive for Desktop data path

## Run locally

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run streamlit_app.py
```

## Use a Google Drive synced folder

Install and sign in to Google Drive for Desktop, create a folder such as `AgriTantra Content OS`, then either:

1. Enter the folder path in the dashboard sidebar; or
2. Set it before starting the app:

```powershell
$env:AGRITANTRA_DRIVE_PATH = 'G:\My Drive\AgriTantra Content OS'
streamlit run streamlit_app.py
```

The app creates these files in that folder:

- `content_plan.csv`
- `metrics.csv`
- `budget.csv`
- `settings.json`
- `generated/` production packs

Do not commit `.streamlit/secrets.toml` or any future Google API credentials.

## Deployment boundary

The current version is designed for a laptop or private machine with Google Drive for Desktop. A public cloud deployment cannot see a desktop-mounted Drive folder. Cloud deployment requires one of these later choices:

- Google Drive API with OAuth/service-account credentials and a private shared folder
- Google Sheets as the persistent data backend
- A managed database

Keep the app private until authentication and cloud storage are configured.

