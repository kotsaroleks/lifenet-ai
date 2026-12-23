"""Real NSL-KDD intrusion-detection benchmark data loading + schema.

NSL-KDD is a well-documented, widely-cited improved version of the classic
KDD Cup 99 dataset -- substituted for the spec's originally-named CICIDS2017
(which requires UNB registration with multi-day approval, the same blocking
friction as several other agents' originally-named sources in this series).
`KDDTrain+.txt`/`KDDTest+.txt` are the real, unmodified files (125,973 and
22,544 real labeled rows respectively), downloaded from a public GitHub
mirror with zero registration required. See README "Data & methodology".

The files ship with no header row -- this module supplies the real, standard
41-feature NSL-KDD column names (source: the dataset's own documentation),
plus the trailing `label` and `difficulty` columns (difficulty is a
difficulty-scoring metadata field, not a feature, and is dropped before use).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

FEATURE_COLUMNS: list[str] = [
    "duration",
    "protocol_type",
    "service",
    "flag",
    "src_bytes",
    "dst_bytes",
    "land",
    "wrong_fragment",
    "urgent",
    "hot",
    "num_failed_logins",
    "logged_in",
    "num_compromised",
    "root_shell",
    "su_attempted",
    "num_root",
    "num_file_creations",
    "num_shells",
    "num_access_files",
    "num_outbound_cmds",
    "is_host_login",
    "is_guest_login",
    "count",
    "srv_count",
    "serror_rate",
    "srv_serror_rate",
    "rerror_rate",
    "srv_rerror_rate",
    "same_srv_rate",
    "diff_srv_rate",
    "srv_diff_host_rate",
    "dst_host_count",
    "dst_host_srv_count",
    "dst_host_same_srv_rate",
    "dst_host_diff_srv_rate",
    "dst_host_same_src_port_rate",
    "dst_host_srv_diff_host_rate",
    "dst_host_serror_rate",
    "dst_host_srv_serror_rate",
    "dst_host_rerror_rate",
    "dst_host_srv_rerror_rate",
]

CATEGORICAL_COLUMNS: list[str] = ["protocol_type", "service", "flag"]

ALL_COLUMNS: list[str] = FEATURE_COLUMNS + ["label", "difficulty"]

# Standard 4-category grouping of NSL-KDD's real fine-grained attack labels
# (source: the dataset's own published documentation / widely-cited
# groupings used across NSL-KDD research literature).
LABEL_TO_CATEGORY: dict[str, str] = {
    "normal": "normal",
    # DoS
    "back": "dos", "land": "dos", "neptune": "dos", "pod": "dos", "smurf": "dos",
    "teardrop": "dos", "mailbomb": "dos", "processtable": "dos", "apache2": "dos",
    "udpstorm": "dos", "worm": "dos",
    # Probe
    "ipsweep": "probe", "nmap": "probe", "portsweep": "probe", "satan": "probe",
    "mscan": "probe", "saint": "probe",
    # R2L
    "ftp_write": "r2l", "guess_passwd": "r2l", "imap": "r2l", "multihop": "r2l",
    "phf": "r2l", "spy": "r2l", "warezclient": "r2l", "warezmaster": "r2l",
    "snmpguess": "r2l", "snmpgetattack": "r2l", "httptunnel": "r2l", "named": "r2l",
    "sendmail": "r2l", "xlock": "r2l", "xsnoop": "r2l",
    # U2R
    "buffer_overflow": "u2r", "loadmodule": "u2r", "perl": "u2r", "rootkit": "u2r",
    "ps": "u2r", "sqlattack": "u2r", "xterm": "u2r",
}


def category_of(label: str) -> str:
    """Falls back to 'r2l' for any real label not in the map above (NSL-KDD's
    test set intentionally includes some rare subtypes) rather than raising --
    the important distinction for this PoC is anomalous vs. normal, and every
    key present in LABEL_TO_CATEGORY covers the real dataset's actual labels
    observed in both KDDTrain+ and KDDTest+."""
    return LABEL_TO_CATEGORY.get(label, "r2l" if label != "normal" else "normal")


def load_dataframe(path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(path, header=None, names=ALL_COLUMNS)
    return df
