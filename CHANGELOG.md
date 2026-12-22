# Changelog

Notable changes to the pipeline, dashboard export and documentation, newest first. The twice-daily automatic data updates are not listed.

## 2026-12-23

### Added
- A "Print map" button on the dashboard's programme tabs. It prints the chosen part of the map on the Horizons A4 landscape template, with a legend, observation counts and scale bar.

### Changed
- Observation symbols on the dashboard are 40% bigger than in the web map.
- The dashboard header no longer shows the username. Hover over "Sign out" to see which account is signed in.

## 2026-12-22

### Changed
- Reorganised the repo: scripts and the notebook are now in `src/`, tests in `tests/` and the resend guide in `docs/`. The Task Scheduler jobs must point to the scripts in `src/`.
- Reordered the README, added a data flow diagram, and corrected the details on public data, emails and the Friday summary.
- Alerted observations are now tracked separately from the ArcGIS Online update. Staff no longer get repeat alerts when that update fails, and alerts that don't send are retried.
- `dashboard_data.json` now holds totals only. Individual sightings were removed because the file is public.
- The dashboard has a new look, and its Home tab now adjusts to the window size. The photo gallery shows only as many photos as fit.

### Added
- Light and dark mode on the dashboard.
- Automated tests for the sign-in, download, alerts, log reading and public file.
- An email to the admin when the iNaturalist sign-in fails or a download is incomplete.
- This changelog.

### Fixed
- An incomplete iNaturalist download now stops the run instead of replacing the online layers with partial data.
- "New since last run" on the dashboard always showed 0, because the export looked for wording the pipeline doesn't write to its log.

### Removed
- The six old Experience Builder pages on the `gh-pages` branch.

## 2026-12-18

- Documented the standalone dashboard page that replaced the Experience Builder app, and its ArcGIS Online item.

## 2026-07-14

- The pipeline checks the ArcGIS Online account and edit rights before changing any layers.
- Alerts that can't be delivered now show in the run summary email.

## 2026-06-29

- Species Management Unit matching now uses the maintained `SMU_Layers.gdb`.
- Moved the published dashboard files to the `gh-pages` branch.
- Fixed the list of notified staff in the run summary, and added automatic clean-up of old logs.

## 2026-05-18

- Added `resend_notifications.py` for resending staff alerts by hand.
- Fixed how the pipeline reports whether emails were sent.

## 2026-03-27

- Fixed programme categorisation errors and added missing taxon IDs.

## 2026-03-23

- Redesigned the dashboard landing page and added managed-site counts.
- The pipeline now fetches observations of every quality grade.

## 2026-03-20

- Added the managed pest plant sites join and updated the email alerts.
- Added `requirements.txt`.

## 2026-03-19

- First version: pipeline scripts, dashboard pages, settings template and README.
