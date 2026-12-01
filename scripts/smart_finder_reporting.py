"""Count actual Smart Finder interventions within one pytest case attempt."""
from contextvars import ContextVar

import pytest


_count = ContextVar("smart_finder_count", default=None)


def record_intervention():
    count = _count.get()
    if count is not None:
        _count.set(count + 1)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    token = _count.set(0)
    try:
        yield
    finally:
        item.user_properties.append(("smart_finder_count", _count.get()))
        _count.reset(token)


def reported_count(test):
    # A rerun can have several properties; the row represents the final attempt.
    for prop in reversed(test.get("user_properties", [])):
        count = prop.get("smart_finder_count")
        if type(count) is int and count >= 0:
            return count
    return None
