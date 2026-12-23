# Core parsing and summarising logic. No third-party dependencies.
from __future__ import annotations

import csv
import hashlib
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from statistics import mean
from typing import Iterable, Union

PathLike = Union[str, Path]

ALIASES = {
    "wearer_id": {"wearer_id", "wearer", "porteur", "id_porteur", "badge_id", "badge"},
    "site": {"site", "clinic", "clinique", "etablissement", "service"},
    "period": {"period", "periode", "month", "mois"},
    "dose_msv": {"dose_msv", "dose", "dose_msv_", "hp10_msv", "hp_10_msv"},
}


@dataclass(frozen=True)
class Reading:
    wearer_id: str
    site: str
    period: str
    dose_msv: float


def _normalise_header(value: str) -> str:
    text = unicodedata.normalize("NFKD", value.strip().lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return text.replace(" ", "_").replace("-", "_").replace("(", "").replace(")", "")


def _field_map(fieldnames):
    mapping = {}
    for raw in fieldnames or []:
        normalised = _normalise_header(raw)
        for canonical, aliases in ALIASES.items():
            if normalised in aliases and canonical not in mapping:
                mapping[canonical] = raw
    missing = [name for name in ALIASES if name not in mapping]
    if missing:
        raise ValueError(
            "Missing required CSV column(s): " + ", ".join(missing)
            + ". Expected wearer_id, site, period, dose_msv "
              "(French headers porteur/site/periode/dose also work)."
        )
    return mapping


def _parse_dose(value, row_number: int) -> float:
    text = str(value or "").strip().replace(",", ".")
    if not text:
        raise ValueError(f"Row {row_number}: dose is empty")
    try:
        dose = float(text)
    except ValueError as exc:
        raise ValueError(f"Row {row_number}: dose {value!r} is not a number") from exc
    if dose < 0:
        raise ValueError(f"Row {row_number}: dose must not be negative")
    return dose


def load_readings(path: PathLike):
    # Load badge readings from a CSV file with English or French headers.
    with open(path, newline="", encoding="utf-8-sig") as handle:
        sample = handle.read(4096)
        handle.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        reader = csv.DictReader(handle, dialect=dialect)
        mapping = _field_map(reader.fieldnames)
        readings = []
        for index, row in enumerate(reader, start=2):
            wearer = str(row.get(mapping["wearer_id"]) or "").strip()
            site = str(row.get(mapping["site"]) or "").strip()
            period = str(row.get(mapping["period"]) or "").strip()
            if not wearer and not site and not period:
                continue
            if not wearer or not site or not period:
                raise ValueError(f"Row {index}: wearer, site and period are all required")
            readings.append(Reading(
                wearer_id=wearer,
                site=site,
                period=period,
                dose_msv=_parse_dose(row.get(mapping["dose_msv"]), index),
            ))
    if not readings:
        raise ValueError("No readings found in CSV file")
    return readings


def _anon(wearer_id: str) -> str:
    return "wearer-" + hashlib.sha256(wearer_id.encode("utf-8")).hexdigest()[:8]


def _stats(readings):
    doses = [r.dose_msv for r in readings]
    return {
        "count": len(doses),
        "total_msv": round(sum(doses), 4),
        "mean_msv": round(mean(doses), 4),
        "max_msv": round(max(doses), 4),
    }


def _group(readings, key):
    groups = {}
    for reading in readings:
        groups.setdefault(key(reading), []).append(reading)
    return {name: _stats(items) for name, items in sorted(groups.items())}


def summarise(readings: Iterable[Reading], review_threshold_msv: float = 1.0,
              anonymize: bool = False):
    # Summarise readings overall, by site and by wearer.
    items = list(readings)
    if not items:
        raise ValueError("No readings to summarise")
    if review_threshold_msv < 0:
        raise ValueError("Review threshold must not be negative")

    def wearer_name(reading):
        return _anon(reading.wearer_id) if anonymize else reading.wearer_id

    flagged = [
        {
            "wearer_id": wearer_name(r),
            "site": r.site,
            "period": r.period,
            "dose_msv": r.dose_msv,
        }
        for r in items if r.dose_msv >= review_threshold_msv
    ]
    flagged.sort(key=lambda item: item["dose_msv"], reverse=True)
    return {
        "overall": _stats(items),
        "periods": sorted({r.period for r in items}),
        "by_site": _group(items, lambda r: r.site),
        "by_period": _group(items, lambda r: r.period),
        "by_wearer": _group(items, wearer_name),
        "review_threshold_msv": review_threshold_msv,
        "flagged_for_review": flagged,
    }


def render_markdown(summary) -> str:
    overall = summary["overall"]
    lines = [
        "# Dosimetry summary",
        "",
        f"- Period(s): {', '.join(summary['periods'])}",
        f"- Readings: {overall['count']}",
        f"- Mean dose: {overall['mean_msv']} mSv",
        f"- Maximum dose: {overall['max_msv']} mSv",
        f"- Review threshold: {summary['review_threshold_msv']} mSv",
        "",
        "## By site",
        "",
        "| Site | Readings | Mean (mSv) | Max (mSv) |",
        "| --- | ---: | ---: | ---: |",
    ]
    for site, stats in summary["by_site"].items():
        lines.append(
            f"| {site} | {stats['count']} | {stats['mean_msv']} | {stats['max_msv']} |"
        )
    lines += ["", "## Flagged for review", ""]
    if summary["flagged_for_review"]:
        for item in summary["flagged_for_review"]:
            lines.append(
                f"- {item['wearer_id']} ({item['site']}, {item['period']}): "
                f"{item['dose_msv']} mSv"
            )
    else:
        lines.append("No readings at or above the review threshold.")
    lines.append("")
    return "\n".join(lines)


def render_csv(summary) -> str:
    """Render per-site and per-period statistics as CSV text."""
    import io

    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["group_type", "group", "readings", "total_msv",
                     "mean_msv", "max_msv"])
    for group_type, groups in (("site", summary["by_site"]),
                               ("period", summary["by_period"])):
        for name, stats in groups.items():
            writer.writerow([group_type, name, stats["count"],
                             stats["total_msv"], stats["mean_msv"],
                             stats["max_msv"]])
    return buffer.getvalue()
