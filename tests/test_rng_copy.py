"""Zufallsquelle: fgf_rng.py ist eine unveränderte Kopie der Vorlage (SplitMix64); der gespeicherte Hash fängt jede Änderung ab, die bekannten Werte den Algorithmus selbst."""

import hashlib
from pathlib import Path

from fgf_rng import SplitMix64

ROOT = Path(__file__).resolve().parent.parent
RNG_SHA256 = "d69b2b2fd67c1234cc0d79249676a662a2189d02803eea7d2edfb04b7a505a3f"
TEMPLATE = ROOT.parent / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py"


def test_rng_source_is_the_unchanged_copy():
    assert hashlib.sha256((ROOT / "fgf_rng.py").read_bytes()).hexdigest() == RNG_SHA256


def test_rng_equals_the_template_when_the_website_repo_is_next_to_it():
    if not TEMPLATE.exists():
        return    # im CI-Klon liegt das Website-Repo nicht daneben; dort gilt der Hash oben
    assert TEMPLATE.read_bytes() == (ROOT / "fgf_rng.py").read_bytes()


def test_splitmix64_known_values_and_range():
    """Referenzwerte des SplitMix64 mit Zustand 0 (Steele/Lea/Flood): erste Ausgabe 0xE220A8397B1DCDAF."""
    r = SplitMix64(0)
    assert r.next_u64() == 0xE220A8397B1DCDAF
    r = SplitMix64(12345)
    vals = [r.below(10) for _ in range(1000)]
    assert min(vals) == 0 and max(vals) == 9
