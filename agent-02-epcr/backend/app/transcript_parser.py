"""Regex/rule-based transcript entity extractor.

Deliberately NOT spaCy or an LLM: the scenario templates in `scenario_templates.py`
use rigid, known phrasing, so a small set of tuned regexes can reliably pull out
chief complaint, medications, exam findings, and disposition -- a genuine (if
narrow) extraction step, rather than the drafting engine simply "already knowing"
the answer. Every extracted value is backed by a `Span` with real character
offsets (straight from the match object, not guesswork) for UI highlighting.
This will NOT generalize to real, messy radio traffic -- see the project README.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_AGE_SEX_RE = re.compile(r"responding to (?P<age>\d{1,3})-year-old (?P<sex>male|female)")
_CHIEF_COMPLAINT_RE = re.compile(r"(?:male|female), (?P<chief_complaint>[^.]+?)\.\s")
_MEDICATION_RE = re.compile(
    r"Administered (?P<dose>[\d.]+\s?(?:mg|mcg)) (?P<med_name>[A-Za-z]+) "
    r"(?P<route>PO|IV|IM|IN|SL|IO|Neb(?:ulizer)?) at (?P<time>\d{2}:\d{2})",
    re.IGNORECASE,
)
_ECG_FINDING_RE = re.compile(r"12-lead shows (?P<ecg_finding>[^.]+)\.")
_GCS_RE = re.compile(r"GCS (?P<gcs_total>\d{1,2})\s*\(E(?P<e>\d)V(?P<v>\d)M(?P<m>\d)\)")
_SPO2_RE = re.compile(r"SpO2 (?P<spo2>\d{1,3})%")
_STROKE_SCALE_RE = re.compile(r"Cincinnati stroke scale positive for (?P<stroke_findings>[^.]+)\.")
_DISPOSITION_RE = re.compile(
    r"Transporting priority (?P<priority>\d) to (?P<destination>[A-Za-z .]+?)"
    r"(?:, (?P<prenotify>[a-z ]+(?:notified|activated)))?\.\s*$"
)

_ROUTE_NORMALIZATION = {"neb": "Neb", "nebulizer": "Neb"}


def _normalize_route(raw: str) -> str:
    lowered = raw.strip().lower()
    return _ROUTE_NORMALIZATION.get(lowered, raw.strip().upper())


@dataclass
class Span:
    start: int
    end: int
    label: str
    text: str


@dataclass
class ParsedTranscript:
    age: int | None = None
    sex: str | None = None
    chief_complaint: str | None = None
    medications: list[dict] = field(default_factory=list)
    findings: list[str] = field(default_factory=list)
    ecg_finding: str | None = None  # set only when a "12-lead shows X" clause was present (a procedure was performed)
    priority: int | None = None
    destination: str | None = None
    destination_prenotified: bool = False
    prenotify_text: str | None = None
    spans: list[Span] = field(default_factory=list)


def _span(match: re.Match, group: str) -> Span:
    return Span(start=match.start(group), end=match.end(group), label=group, text=match.group(group))


def parse_transcript(text: str) -> ParsedTranscript:
    parsed = ParsedTranscript()
    spans: list[Span] = []

    age_sex_match = _AGE_SEX_RE.search(text)
    if age_sex_match:
        parsed.age = int(age_sex_match.group("age"))
        parsed.sex = age_sex_match.group("sex")
        spans.append(_span(age_sex_match, "age"))
        spans.append(_span(age_sex_match, "sex"))

    chief_complaint_match = _CHIEF_COMPLAINT_RE.search(text)
    if chief_complaint_match:
        parsed.chief_complaint = chief_complaint_match.group("chief_complaint")
        spans.append(_span(chief_complaint_match, "chief_complaint"))

    for med_match in _MEDICATION_RE.finditer(text):
        parsed.medications.append(
            {
                "name": med_match.group("med_name").lower(),
                "dose": med_match.group("dose"),
                "route": _normalize_route(med_match.group("route")),
                "time": med_match.group("time"),
            }
        )
        for group in ("dose", "med_name", "route", "time"):
            spans.append(Span(med_match.start(group), med_match.end(group), f"medication_{group}", med_match.group(group)))

    ecg_match = _ECG_FINDING_RE.search(text)
    if ecg_match:
        parsed.ecg_finding = ecg_match.group("ecg_finding")
        parsed.findings.append(ecg_match.group("ecg_finding"))
        spans.append(_span(ecg_match, "ecg_finding"))

    gcs_match = _GCS_RE.search(text)
    if gcs_match:
        gcs_text = f"GCS {gcs_match.group('gcs_total')} (E{gcs_match.group('e')}V{gcs_match.group('v')}M{gcs_match.group('m')})"
        parsed.findings.append(gcs_text)
        spans.append(Span(gcs_match.start(), gcs_match.end(), "gcs", gcs_text))

    spo2_match = _SPO2_RE.search(text)
    if spo2_match:
        spo2_text = f"SpO2 {spo2_match.group('spo2')}%"
        parsed.findings.append(spo2_text)
        spans.append(Span(spo2_match.start(), spo2_match.end(), "spo2", spo2_text))

    stroke_match = _STROKE_SCALE_RE.search(text)
    if stroke_match:
        raw = stroke_match.group("stroke_findings")
        individual = [item.strip() for item in re.split(r",\s*(?:and\s+)?", raw) if item.strip()]
        parsed.findings.extend(individual)
        spans.append(_span(stroke_match, "stroke_findings"))

    disposition_match = _DISPOSITION_RE.search(text)
    if disposition_match:
        parsed.priority = int(disposition_match.group("priority"))
        parsed.destination = disposition_match.group("destination")
        prenotify = disposition_match.group("prenotify")
        parsed.destination_prenotified = prenotify is not None
        parsed.prenotify_text = prenotify
        spans.append(_span(disposition_match, "priority"))
        spans.append(_span(disposition_match, "destination"))
        if prenotify is not None:
            spans.append(_span(disposition_match, "prenotify"))

    spans.sort(key=lambda s: s.start)
    parsed.spans = spans
    return parsed
