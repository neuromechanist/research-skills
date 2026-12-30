"""CI coverage for validate_fonts.py's viewBox-aware physical-point sizing (issue #52).

Drives the same cases as the standalone fixture
(plugins/figures/skills/scientific-figure/examples/validate_failure_case.py) through
pytest, and unit-checks the root user-unit -> point scale for mm/pt/cm/unitless viewBoxes.
Real SVG parsing, no mocks. Needs lxml.

Run: uv run --with pytest --with lxml pytest tests/ -q
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VF_DIR = ROOT / "plugins" / "figures" / "skills" / "scientific-figure" / "scripts"
EX_DIR = ROOT / "plugins" / "figures" / "skills" / "scientific-figure" / "examples"
sys.path.insert(0, str(VF_DIR))
sys.path.insert(0, str(EX_DIR))

pytest.importorskip("lxml")

from lxml import etree  # noqa: E402
from validate_fonts import _root_unit_to_pt, validate  # noqa: E402
import validate_failure_case as vfc  # noqa: E402


@pytest.mark.parametrize("case", vfc.CASES, ids=[c[0] for c in vfc.CASES])
def test_validate_case(tmp_path, case):
    label, svg, journal, exp_issues, exp_checked, exp_skipped = case
    p = tmp_path / "case.svg"
    p.write_text(svg)
    r = validate(p, journal)
    assert r["issue_count"] == exp_issues, f"{label}: issue_count"
    assert r["checked_count"] == exp_checked, f"{label}: checked_count"
    assert r["skipped_count"] == exp_skipped, f"{label}: skipped_count"


@pytest.mark.parametrize(
    "width,vb_w,expected",
    [
        ("89mm", 89, 72.0 / 25.4),    # mm viewBox -> ~2.835 pt/unit
        ("100mm", 100, 72.0 / 25.4),
        ("10cm", 100, 72.0 / 25.4),   # 10cm = 100mm over 100 units
        ("200pt", 200, 1.0),          # pt viewBox (matplotlib) -> 1.0 pt/unit
        ("2in", 144, 1.0),            # 2in = 144pt over 144 units
        ("6pc", 72, 1.0),             # 6pc = 72pt over 72 units
        ("384px", 384, 72.0 / 96.0),  # px width: 1 user unit = 1 px = 0.75 pt
        ("100", 100, 1.0),            # unit-less width -> legacy 1:1 (unaffected)
    ],
)
def test_root_unit_to_pt(width, vb_w, expected):
    root = etree.fromstring(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" viewBox="0 0 {vb_w} 10"/>'.encode()
    )
    assert _root_unit_to_pt(root) == pytest.approx(expected, rel=1e-3)


def test_no_viewbox_is_neutral():
    root = etree.fromstring(
        b'<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="50mm"/>'
    )
    assert _root_unit_to_pt(root) == 1.0


def test_comma_separated_viewbox():
    root = etree.fromstring(
        b'<svg xmlns="http://www.w3.org/2000/svg" width="89mm" viewBox="0,0,89,40"/>'
    )
    assert _root_unit_to_pt(root) == pytest.approx(72.0 / 25.4, rel=1e-3)


def test_real_schematic_svg_passes_nature():
    """The committed hand-authored schematic (mm-viewBox, bare font-sizes of 1.764 and
    2.117 user units = 5 and 6 pt) is the artifact that motivated the fix. Pre-fix it
    would have falsely failed as ~2 pt; it must now pass cleanly."""
    schematic = ROOT / "plugins" / "figures" / "skills" / "svg-figure" / "examples" / "schematic.svg"
    r = validate(schematic, "nature")
    assert r["issue_count"] == 0
    assert r["checked_count"] == 5
    assert r["root_unit_to_pt"] == pytest.approx(72.0 / 25.4, rel=1e-3)


@pytest.mark.parametrize(
    "root_attrs,size,expected_pt",
    [
        ('width="200pt" viewBox="0 0 200 100"', "5px", 5.0),  # pt viewBox: px == pt
        ('width="100mm" viewBox="0 0 100 50"', "1.5px", 1.5 * 72.0 / 25.4),  # mm viewBox
        ('width="400" viewBox="0 0 400 200"', "5px", 3.75),  # no physical scale: CSS px
        ("", "5px", 3.75),
    ],
)
def test_px_font_size_reported_pt(tmp_path, root_attrs, size, expected_pt):
    """The reported size, not just the pass/fail count: px follows the root scale when the
    root has one and is a CSS pixel (0.75 pt) when it does not (issue #113)."""
    p = tmp_path / "px.svg"
    p.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" {root_attrs}>'
        f'<text x="1" y="2" font-size="{size}">t</text></svg>'
    )
    r = validate(p, "cell")  # Cell's 6pt minimum makes every case an issue
    assert r["issue_count"] == 1
    assert r["issues"][0]["specified_pt"] == pytest.approx(expected_pt, abs=1e-3)


@pytest.mark.parametrize("size", ["6pt", "8px", "0.5pc", "2.116667mm", "0.2116667cm", "0.08333333in"])
def test_absolute_font_size_in_user_space(tmp_path, size):
    """Each length is about 8 user units, then halved by the group transform."""
    path = tmp_path / "scaled.svg"
    path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="100pt" viewBox="0 0 100 50">'
        f'<g transform="scale(0.5)"><text font-size="{size}">x</text></g></svg>',
        encoding="utf-8",
    )
    (issue,) = validate(path, "cell")["issues"]
    assert issue["specified_pt"] == pytest.approx(8.0, abs=1e-3)
    assert issue["effective_pt"] == pytest.approx(4.0, abs=1e-3)


@pytest.mark.parametrize(
    "attrs, expected",
    [
        ('width="50pt" viewBox="0 0 100 50"', 2.0),
        ('width="100mm" viewBox="0 0 100 50"', 4 * 72 / 25.4),
        ('width="100pt"', 3.0),
        ('width="100" viewBox="0 0 100 50"', 3.0),
    ],
)
def test_absolute_font_size_root_scale(tmp_path, attrs, expected):
    path = tmp_path / "root.svg"
    path.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" {attrs}>'
        '<text style="font-size: 3pt" transform="scale(0.5)">x</text></svg>',
        encoding="utf-8",
    )
    (issue,) = validate(path, "cell")["issues"]
    assert issue["specified_pt"] == pytest.approx(expected, abs=1e-3)
    assert issue["effective_pt"] == pytest.approx(expected / 2, abs=1e-3)


@pytest.mark.parametrize("size, expected_issues", [("4.5pt", 0), ("4.49pt", 1), ("6pt", 0)])
def test_absolute_font_size_at_minimum(tmp_path, size, expected_issues):
    path = tmp_path / "minimum.svg"
    path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="100pt" viewBox="0 0 100 50">'
        f'<text font-size="{size}">x</text></svg>',
        encoding="utf-8",
    )
    assert validate(path, "cell")["issue_count"] == expected_issues
