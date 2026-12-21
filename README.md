# RPMP iNaturalist Dashboard

Repository supporting the **RPMP iNaturalist Dashboard**, a standalone web page registered in ArcGIS Online as a Web Mapping Application (it replaced the earlier Experience Builder app in December 2026).  
Contains the Python pipelines that extract and process iNaturalist observations, the automated data export, and (on the `gh-pages` branch) the dashboard page itself.

---

## Purpose

Horizons Regional Council runs a [collection project on iNaturalist](https://www.inaturalist.org/projects/horizons-regional-council-pest-plants) that automatically aggregates public observations of RPMP pest plant species made within the regional boundary — no joining required.

This repo automates the process of:

1. **Pulling observations** from the iNaturalist API
2. **Categorising them** by RPMP programme (Eradication, Progressive Containment, Exclusion)
3. **Spatially joining** them to SMU (Species Management Unit) polygons and operating areas
4. **Intersecting** Eradication and Progressive Containment observations against managed pest plant sites to flag whether each observation falls within an existing managed site
5. **Exporting** the results to an internal GDB and pushing them to ArcGIS Online (AGOL)
6. **Sending email alerts** to field staff when new priority observations are recorded
7. **Updating a JSON file** (`dashboard_data.json`) that feeds the summary figures on the dashboard's Home tab

### How the data flows

```mermaid
flowchart LR
    subgraph triggers["What starts it"]
        schedule["Schedule:<br/>twice a day"]
        manual["Run by hand:<br/>resend missed alerts"]
        viewer["Council staff open<br/>the dashboard"]
    end

    subgraph sources["Data sources"]
        inat[("iNaturalist<br/>observations")]
        gis[("Council GIS:<br/>management units and<br/>operating areas")]
        layers[("ArcGIS Online map layers:<br/>managed sites, land parcels,<br/>containment zones")]
    end

    subgraph pipeline["Main pipeline"]
        login{"iNaturalist<br/>sign-in valid?<br/>If not, stop"}
        process["Fetch observations, sort by<br/>programme, match to<br/>areas and managed sites"]
        account{"Right ArcGIS account<br/>and edit rights?<br/>If not, skip this update"}
    end

    subgraph saved["Where results are saved"]
        gdb[("Internal geodatabase<br/>and run log")]
        online[("ArcGIS Online<br/>observation layers")]
        summary[("Public summary file<br/>on GitHub Pages")]
    end

    export["Dashboard export:<br/>build summary figures"]

    subgraph used["Who uses it"]
        email["Emails: alerts to field staff,<br/>run report to admin"]
        dashboard["Dashboard<br/>web page"]
    end

    schedule -.-> login
    schedule -.->|"a few minutes later"| export
    manual -.-> email
    viewer -.->|"sign in"| dashboard

    login -->|"yes"| process
    inat -->|"copied"| process
    gis -->|"area details copied"| process
    layers -->|"site matches copied"| process
    process --> gdb
    process -->|"new priority sightings"| email
    gdb --> account
    account -->|"yes, replace all"| online
    gdb --> export
    export --> summary

    online ==>|"live"| dashboard
    layers ==>|"live"| dashboard
    inat ==>|"photos, live"| dashboard
    summary ==>|"Home tab figures"| dashboard
    online ==>|"for resends"| email
```

Cylinders are stored data, boxes are steps or people, diamonds are checks, and dotted arrows show what starts something; solid arrows copy data during a run, and thick arrows read it at the moment it is needed. The main point: observations are a copy refreshed twice a day, and the dashboard reads that copy, along with the managed sites and other map layers, live each time someone signs in.

---

## Owner

**Biodata Information Advisor, Horizons Regional Council**  
Contact the Biodata Information Advisor with questions about the pipeline or the dashboard.

If you are setting this up after a staff change, see [Setup](#setup) and request credentials from your manager or IT.

---

## Data handling

This repo is **public**. It holds code and documentation only.

| Data | Where it is kept | Who can see it |
|---|---|---|
| Observations, including exact coordinates where iNaturalist shares them for hidden locations | Internal geodatabase and ArcGIS Online (AGOL) layers | Controlled by network access and AGOL sharing |
| Managed sites, land parcels and containment zones | AGOL | Controlled by AGOL sharing |
| `dashboard_data.json` | `gh-pages` branch | **Anyone.** Totals only, never details of individual sightings |
| Settings, staff emails and credentials | `config.py` and the iNaturalist token file | Local only, ignored by Git |
| Run logs | `logs/` and the dashboard log folder | Local only, ignored by Git |

**Before committing:** clear all notebook outputs, and never add site names, locations, staff details or individual sightings to code, documentation, HTML or JSON.

### Credentials and settings

All sensitive values (API keys, passwords, email addresses, file paths) are stored in `config.py`, which is **excluded from Git** via `.gitignore`.

| What | Where |
|------|-------|
| iNaturalist Client ID & Secret | `config.py` → `INAT_CLIENT_ID`, `INAT_CLIENT_SECRET` |
| AGOL sign-in | The pipeline uses the signed-in **ArcGIS Pro** session (`GIS("pro")`), which must be the service owner set in `config.py` → `AGOL_EXPECTED_USERNAME`. (`AGOL_USERNAME`/`AGOL_PASSWORD` are not used: the org signs in with SSO.) |
| Internal network paths | `config.py` → `GDB_SMU_PATH`, `SDE_PATH`, `OUTPUT_GDB`, etc. |
| SMTP server & sender email | `config.py` → `SMTP_SERVER`, `SENDER_EMAIL`, `SENDER_NAME` |
| Staff email addresses | `config.py` → `STAFF_EMAILS` |
| Area-to-staff mapping | `config.py` → `AREA_TO_STAFF` |

To set up on a new machine, copy `config.example.py` to `config.py` and fill in the values.  
Contact the Biodata Information Advisor for credentials if you don't have them.

---

## Environment

- **Windows with ArcGIS Pro 3.x.** Tested with ArcGIS Pro 3.5.3 and Python 3.11.11.
- **A cloned ArcGIS Pro Python environment** (`arcpro-scripts-3-5`). `arcpy` comes with ArcGIS Pro and can't be installed with pip.
- **`requirements.txt`** lists the other packages and their versions.
- **Access needed:** the internal network folders and mail server, and ArcGIS Pro signed in as the account that owns the AGOL service.

---

## Setup

### 1. Clone the repo
```
git clone https://github.com/HorizonsRC/RPMP-iNaturalist.git
cd RPMP-iNaturalist
```

### 2. Create your config file
```
copy config.example.py config.py
```
Open `config.py` and fill in the real values — see the comments inside for guidance.  
**Never commit `config.py` to GitHub.** It is listed in `.gitignore` so Git will ignore it automatically.

### 3. Install dependencies
This project runs inside the **ArcGIS Pro Python environment** (which includes `arcpy`).  
Open the ArcGIS Pro Python command prompt and run:
```
pip install -r requirements.txt
```
This installs all required packages at the correct versions in one command. Note that `arcpy` is not included — it is bundled with ArcGIS Pro 3.x and cannot be installed via pip.

### 4. Generate the iNaturalist OAuth token
On first run, you need to generate an OAuth token using the notebook (`src/RPMP_iNat.ipynb`).  
Open it in ArcGIS Pro, run the OAuth Authentication cell, and follow the prompts to log in and authorise.  
The token is saved to the path set in `config.py` (`INAT_TOKEN_FILE`) and reused automatically after that.

---

## Deployment

### Scheduled scripts

Two Windows Task Scheduler jobs run the scripts from this folder:

| Job | Script | Times |
|---|---|---|
| iNaturalist RPMP Pipeline | `src\RPMP_iNat_PROD.py` | 5:00 am and 5:05 pm |
| RPMP iNaturalist Dashboard Export | `src\iNat_Dashboard_Export.py` | 5:10 am and 5:15 pm |

**Saved changes are live straight away.** The jobs run whatever is saved in this folder, whether or not it has been committed. After changing a script, run the [tests](#tests), then run the job by hand from Task Scheduler and check the summary email.

If you move or rename a script, update its path in Task Scheduler before the next run.

### Dashboard page

GitHub Pages serves this repo from the **`gh-pages`** branch, root folder
(Settings → Pages → Source: Deploy from a branch → `gh-pages` / `/ (root)`). Changes can take a few minutes to appear; hard-refresh (Ctrl+F5) to see them.

**Editing the dashboard:** work in the gh-pages worktree at
`D:\Scripts\iNaturalist-pages\html\` and commit/push from there — `main` does not
contain the HTML. The worktree was created with
`git worktree add --orphan -b gh-pages D:\Scripts\iNaturalist-pages`.

---

## Tests

The tests cover the parts most likely to cause silent problems: the iNaturalist sign-in and download, staff alerts, reading the pipeline log, and keeping individual sightings out of the public file.

They use made-up data, fake settings and a fake mailer. They don't open `config.py`, contact iNaturalist or AGOL, or send emails. Run them from the repo folder with the ArcGIS Pro Python:

```powershell
& "$env:LOCALAPPDATA\ESRI\conda\envs\arcpro-scripts-3-5\python.exe" tests\run_all.py
```

The tests don't cover the spatial joins, the geodatabase export, the AGOL update or the notebook. Check those with a real run.

---

## Repo layout

```
RPMP-iNaturalist/
│
├── src/
│   ├── RPMP_iNat_PROD.py            # Main pipeline — runs twice daily via Task Scheduler
│   ├── iNat_Dashboard_Export.py     # Dashboard JSON updater — runs after main pipeline
│   ├── inat_email_notifications.py  # Email alert module — called by the main pipeline
│   ├── resend_notifications.py      # Backup script — manually resend staff alerts after a pipeline failure
│   ├── extract_uncategorized.py     # Utility — list iNat obs not matched to any RPMP programme
│   └── RPMP_iNat.ipynb              # Interactive notebook version — setup, testing and token generation
│
├── tests/                           # Automated tests — run tests/run_all.py
├── docs/
│   └── RESEND_NOTIFICATIONS_README.md  # How to use resend_notifications.py
├── logs/                            # Pipeline run logs (contents ignored by Git)
│
├── README.md
├── CHANGELOG.md
├── requirements.txt                 # Python packages — install with: pip install -r requirements.txt
├── config.example.py                # Template for config.py
├── config.py                        # LOCAL ONLY — never committed (in .gitignore)
└── .gitignore
```

> **Note:** The published site (the dashboard page in `html/` and the auto-updated
> `dashboard_data.json`) lives on the **`gh-pages`** branch, not `main`. The
> dashboard export pushes the JSON there via a git worktree. See
> [The Dashboard](#the-dashboard-rpmp-dashboardhtml) below.

---

## Scripts

### `src/RPMP_iNat_PROD.py` — Main Pipeline

**What it does:**
- Authenticates with the iNaturalist API using a stored OAuth token
- Fetches all observations from the Horizons RPMP iNaturalist project
- Categorises each observation by programme (Eradication / Progressive Containment / Exclusion)
- Performs spatial joins against SMU polygon layers in the internal GDB
- Intersects Eradication and Progressive Containment observations against managed pest plant sites (see [Managed Pest Plant Sites Join](#managed-pest-plant-sites-join) below)
- Exports four feature classes to the output GDB:
  - `iNat_Eradication`
  - `iNat_ProgressiveContainment`
  - `iNat_Exclusion`
  - `iNat_AllProgrammes`
- Pushes updated features to the hosted AGOL feature service
- Detects new observations since the last run and sends email alerts to relevant field staff. An alert that fails to send is retried on the next run, whether or not the AGOL update worked

**If the iNaturalist download fails partway:** the run stops before changing any data, emails the admin, and tries again at the next scheduled run.

**Schedule:** Runs twice daily via Windows Task Scheduler (set up on local machine).

**Logs:** Written to the `logs/` folder (ignored by Git).

---

### `src/RPMP_iNat.ipynb` — Interactive Notebook

**What it does:**
- Mirrors the functionality of `RPMP_iNat_PROD.py` but runs cell by cell in ArcGIS Pro
- Used for first-time OAuth token generation, testing, and exploring outputs interactively
- Useful for troubleshooting — you can run individual sections and inspect intermediate results without running the full pipeline

**When to use it:**
- Setting up on a new machine (token generation)
- Testing changes before deploying to the scheduled script
- Diagnosing issues with specific steps (spatial joins, AGOL updates, etc.)

> **Note:** Clear all cell outputs before committing this file to GitHub (**Edit → Clear All Outputs** in ArcGIS Pro). Outputs may contain sensitive information from previous runs.

---

### `src/inat_email_notifications.py` — Email Alert Module

**What it does:**
- Called by `RPMP_iNat_PROD.py` — not run directly
- Sends **immediate alerts** to the responsible field staff member when new Eradication or Exclusion species are detected
- Sends a **Friday summary** alongside the alerts when a Friday run finds new Eradication or Exclusion observations. It covers that run only, not the whole week, and does not include Progressive Containment
- Sends a **run summary** to the admin email when a run reaches the end, including when the AGOL update failed. A run that stops because of a failed iNaturalist sign-in or an incomplete download sends a "STOPPED" email instead. Other early stops send nothing, so **if no email arrives, check the latest log in `logs/`**
- Contains a **token expiry warning** email, but the scheduled pipeline does not currently send it. There is no advance warning; the "STOPPED (sign-in needed)" email arrives once the token has stopped working, with the steps to fix it

**Email recipients** are configured in `config.py` via `STAFF_EMAILS` and `AREA_TO_STAFF` — kept out of GitHub because they contain internal staff details.

**Testing mode:** Set `TESTING_MODE = True` at the top of the script to redirect all emails to a test address without notifying real staff.

---

### `src/resend_notifications.py` — Backup Script (Manual)

**What it does:**
- Manually re-sends Eradication / Exclusion alert emails when the main
  pipeline failed to send them
- Pulls from the same AGOL hosted layers and uses the same email template
  as the main pipeline — staff get an identical-looking alert
- Two filtering modes:
  - Default: filter AGOL features by `observed_on` within the past N days
  - `--by-upload-date`: query iNat directly for observations *uploaded*
    in the past N days, then intersect with AGOL to pick up staff
    assignment. Use this when catching up after a known pipeline failure
- Defaults to dry-run — only sends when `--send` is passed

**When to use it:**
- The scheduled run failed and you need to backfill notifications
- Verifying which staff would have been pinged for a given window

**Full usage:** see [`RESEND_NOTIFICATIONS_README.md`](docs/RESEND_NOTIFICATIONS_README.md).

---

### `src/extract_uncategorized.py` — Diagnostic Utility

**What it does:**
- Lists iNaturalist observations in the Horizons project whose taxon ID
  doesn't match any RPMP programme species list
- Writes two CSVs (`uncategorized_observations.csv` and
  `uncategorized_observations_with_urls.csv`) to the current directory
- Useful for spotting new species or taxon IDs that should be added to
  the programme lists in `RPMP_iNat_PROD.py`

**When to use it:** Run manually whenever the main pipeline log reports
uncategorised observations, or as a periodic audit.

---

### `src/iNat_Dashboard_Export.py` — Dashboard JSON Updater

**What it does:**
- Reads the latest output GDB written by the main pipeline
- Parses the most recent pipeline log to extract run status (AGOL update, email alerts, warnings)
- Optionally queries AGOL directly for live feature counts as a cross-check
- Builds `dashboard_data.json` with observation counts, date breakdowns, species breakdowns, and run status. This file is public, so it holds totals only, never details of individual sightings
- Commits and pushes `dashboard_data.json` to the **`gh-pages`** branch (via a git worktree at `D:\Scripts\iNaturalist-pages`) so the dashboard's Home tab can fetch it

**Schedule:** Run via Task Scheduler a few minutes after `RPMP_iNat_PROD.py` completes.

---

### Managed Pest Plant Sites Join

Eradication and Progressive Containment observations are intersected against the **BioS Pest Plant Sites** hosted feature layer on AGOL to determine whether each observation falls within an existing managed site.

**Source layer:** `BioS_Pest_Plants_Sites` (FeatureServer/0)  
**Filter applied before intersect:**

| iNaturalist Programme | Site `projectType` filter |
|---|---|
| Eradication | `Eradication` |
| Progressive Containment | `Progressive Containment - Mapped` |

Additional filters: `activeSite = 'Y'` (excludes historic sites), species-matched on `specieID` field, 10m buffer applied to site boundaries.

**Fields added to `iNat_Eradication` and `iNat_ProgressiveContainment`:**

| Field | Alias | Type | Description |
|---|---|---|---|
| `is_in_site` | In Managed Site (Y/N) | String | Whether the observation falls within or within 10m of an active managed site of the same species |
| `BaseSiteID` | Managed Site ID (if applicable) | String | The BaseSiteID of the intersected site, or `Null` if no match |

Observations where `is_in_site = 'N'` may indicate a new infestation outside of existing managed areas and should be assessed by the relevant field staff.

---

## The Dashboard (`rpmp-dashboard.html`)

The dashboard is a single web page built with the ArcGIS Maps SDK for JavaScript (4.30). It replaced the Experience Builder app in December 2026.

| | |
|---|---|
| Page | `https://horizonsrc.github.io/RPMP-iNaturalist/html/rpmp-dashboard.html` |
| Source | `gh-pages` branch → `html/rpmp-dashboard.html` |
| AGOL item | Web Mapping Application item pointing at the page URL, shared with the Biosecurity Pest Plants group |
| Web map | `2be55f2df16f463099d0759845ab376f` (observations, managed sites, land parcels, PC containment zones) |
| Sign-in | OAuth via an AGOL **Developer credentials** item (client ID `APP_ID` in the page; redirect URL = the page URL). The client ID is not a secret. |

**What it does:**
- **Home tab:** summary figures and programme cards from `dashboard_data.json`, plus a *Recent sightings* photo gallery queried live from the observations service. Clicking a photo opens that observation on the map.
- **Programme tabs** (Exclusion / Eradication / Progressive Containment): a filter panel (period, species, operating area, in managed site, zone), the map, and a details panel for whatever is clicked. Filters apply to both the map and the panel figures. Only observations, managed sites, PC zones and land parcels are clickable.
- **Map layer toggles:** land parcels (off by default; they only draw at city scale) and PC containment zones (show the zone layer for the species picked in the Species filter).
- A **? Help** button in the header explains how to use it.

**Access and security:** the repo, the page and `dashboard_data.json` are public. The JSON holds summary totals only, and anyone can read it without signing in. Observations, managed sites and map layers load from AGOL after a Horizons sign-in, so **what people can see there is controlled by the sharing on the web map and its layers**, not by the AGOL app item. Never put site names, locations or individual sightings into the HTML or the JSON.

**Pop-ups** come from the web map (Arcade in Map Viewer). Edit them there, not in the page.

**Things that can break it:**
- **Changing the web map.** The page finds observation layers by title or service URL; the managed sites layer by its fields (`specieName`, `OperatingArea`); land parcels by the `VnzLand` field or a group titled "Land Parcels…"; and PC zones by a group titled "Progressive Containment Zone…" containing layers titled "Progressive Containment Zones - &lt;species&gt;". Renaming those will stop the related filter or toggle working.
- **Moving the page URL.** Update the redirect URL on the Developer credentials item and the URL on the AGOL app item.
- **Adding a species.** As well as the pipeline mappings, update `SPECIES` (code → label), the programme's `species` text and `listSize` in `PROGS`, and for PC species `ZONE_NAMES`.

