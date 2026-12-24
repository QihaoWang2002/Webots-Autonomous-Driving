"""Optional assets for the standalone portfolio distribution."""

from pathlib import Path

import pytest


@pytest.fixture(scope="session")
def recorded_frames() -> None:
    """Only an absent dataset is optional. Partial or damaged data must fail."""
    if not (Path(__file__).parent / "data" / "recordings").is_dir():
        pytest.skip("Optional Webots recordings are not distributed (see README_EN.md)")
