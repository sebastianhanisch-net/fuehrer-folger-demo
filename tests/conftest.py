"""Gemeinsame Fixtures: das Handbeispiel „Umgehung“, an dem jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b).

Vier Orte s, a, b, t; Straßen (Fahrzeit c / Exposition w): e0 s–t 3/7, e1 s–a 3/3, e2 a–t 1/2, e3 s–b 4/1, e4 b–t 2/1, e5 a–b 1/1.
Fünf Wege: P0 = e0 (c 3, w 7); P1 = e1,e2 (4, 5); P2 = e3,e4 (6, 2); P3 = e1,e5,e4 (6, 5); P4 = e3,e5,e2 (6, 4). Alles von Hand nachgerechnet (siehe README)."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fgf_core as K  # noqa: E402
import fgf_net as N  # noqa: E402


@pytest.fixture(scope="session")
def umgehung():
    return N.umgehung_net()


@pytest.fixture(scope="session")
def umgehung_resp(umgehung):
    return K.enumerate_responses(umgehung, 2)
