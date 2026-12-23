# Dose Report Kit

A small, privacy-conscious Python toolkit for turning occupational dosimetry
badge readings (CSV) into clear summaries for clinics and radiation-protection
teams.

The project exists because small clinics often receive badge readings as
spreadsheets and need a simple, auditable way to check, summarise and share
period results without sending identifiable wearer data around.

> **Privacy first:** never commit real wearer, patient or clinic data to this
> repository or to issues. Use synthetic examples only. The `--anonymize`
> option replaces wearer IDs with short hashes in reports.
>
> **Not regulatory advice:** review thresholds are configurable by the user.
> Always follow your local radiation-protection regulations and your
> dosimetry service provider's guidance.

## Features

- Reads CSV exports with English or French headers
  (`wearer_id/site/period/dose_msv` or `porteur/site/periode/dose`)
- Accepts decimal commas (`0,42`) common in French spreadsheets
- Validates missing, negative or non-numeric doses with row numbers
- Summarises readings by site, wearer and period: count, total, mean, maximum
- Flags readings at or above a user-configured review threshold
- Optional anonymisation of wearer IDs in output
- Markdown, JSON or CSV output (`--format csv`), usable as a CLI or a Python library
- No runtime dependencies; Python 3.10+

## Quick start

```bash
pip install .
dose-report-kit examples/readings.synthetic.csv --threshold 1.0 --anonymize
dose-report-kit examples/readings.synthetic.fr.csv --format csv
```

Example input (synthetic data only):

```csv
wearer_id,site,period,dose_msv
W-001,Clinic A,2026-01,0.42
W-002,Clinic A,2026-01,1.15
```

## Library use

```python
from dose_report_kit import load_readings, summarise

readings = load_readings("readings.csv")
summary = summarise(readings, review_threshold_msv=1.0, anonymize=True)
print(summary["overall"])
```

## En français

Dose Report Kit transforme un fichier CSV de lectures de badges dosimétriques
en résumé clair par site et par porteur, avec signalement des doses au-dessus
d'un seuil de revue configurable et anonymisation optionnelle des identifiants.
Ne déposez jamais de données réelles de porteurs ou de patients dans ce dépôt.

## Contributing

Issues and pull requests are welcome, especially: new CSV dialects from
dosimetry providers, French/Arabic translations, and report formats.
See [CONTRIBUTING.md](CONTRIBUTING.md). Please use synthetic data in examples.

## Licence

MIT — see [LICENSE](LICENSE).
