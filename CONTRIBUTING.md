# Contributing

Thanks for helping small clinics handle dosimetry reporting safely.

- Use **synthetic data only** in issues, tests and examples. Never share real
  wearer, patient or clinic data.
- Run tests before opening a pull request:
  `PYTHONPATH=src python -m unittest discover -s tests`
- Keep the core dependency-free and Python 3.10+ compatible.
- Translations (French, Arabic) and new provider CSV dialects are especially
  welcome. Describe the header names your provider uses, with fake rows.
- Thresholds in examples are illustrative, not regulatory guidance.
