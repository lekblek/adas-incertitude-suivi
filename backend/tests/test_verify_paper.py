from pathlib import Path

from adas_uncertainty.verify_paper import verify


def test_article_numbers_match_exports() -> None:
    root = Path(__file__).resolve().parents[2] / "paper"
    bad = [n for n, ok, _ in verify(root) if not ok]
    assert bad == []
