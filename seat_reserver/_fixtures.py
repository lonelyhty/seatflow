"""Synthetic institution for offline tests. Never used as an application default."""
from .model import Settings
from .schools import SchoolEntry


ENTRY_URL = SchoolEntry("fixture-department", "101").url
CAMPUS = "模拟图书馆"


def fixture_settings(**overrides) -> Settings:
    defaults = dict(school_name="示例学校", entry_url=ENTRY_URL, campus=CAMPUS, floor="3F")
    return Settings(**{**defaults, **overrides})
