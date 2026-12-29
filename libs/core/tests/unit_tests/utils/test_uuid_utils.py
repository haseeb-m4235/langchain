import importlib.util
import time
from collections.abc import Callable
from uuid import UUID

import pytest

from langchain_core.utils.uuid import uuid7


def _uuid_v7_ms(uuid_obj: UUID | str) -> int:
    """Extract milliseconds since epoch from a UUIDv7 using string layout.

    UUIDv7 stores Unix time in ms in the first 12 hex chars of the canonical
    string representation (48 msb bits).
    """
    s = str(uuid_obj).replace("-", "")
    return int(s[:12], 16)


def test_uuid7() -> None:
    """Some simple tests."""
    # Note the sequence value increments by 1 between each of these uuid7(...) calls
    ns = time.time_ns()
    ms = ns // 1_000_000
    out1 = str(uuid7(ns))

    # Verify that the timestamp part matches
    out1_ms = _uuid_v7_ms(out1)
    assert out1_ms == ms


def _uuid7_split_time(timestamp: int, nanos: int) -> UUID:
    """Stand-in with the `uuid7` signature of uuid-utils 0.x."""
    return UUID(int=(timestamp * 1_000 + nanos // 1_000_000) << 80)


def _uuid7_nanoseconds(*, nanoseconds: int) -> UUID:
    """Stand-in with the `uuid7` signature of uuid-utils 1.x."""
    return UUID(int=(nanoseconds // 1_000_000) << 80)


@pytest.mark.parametrize("installed_uuid7", [_uuid7_split_time, _uuid7_nanoseconds])
def test_uuid7_explicit_time_supports_both_uuid_utils_signatures(
    installed_uuid7: Callable[..., UUID], monkeypatch: pytest.MonkeyPatch
) -> None:
    """An explicit time works with the uuid-utils 0.x and 1.x signatures."""
    monkeypatch.setattr("uuid_utils.compat.uuid7", installed_uuid7)
    # The signature is checked at import, so run a separate copy of the module.
    spec = importlib.util.find_spec("langchain_core.utils.uuid")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    ns = 1_767_000_000_123_456_789
    assert _uuid_v7_ms(module.uuid7(ns)) == ns // 1_000_000


def test_monotonicity() -> None:
    """Test that UUIDs are monotonically increasing."""
    last = ""
    for n in range(100_000):
        i = str(uuid7())
        if n > 0 and i <= last:
            msg = f"UUIDs are not monotonic: {last} versus {i}"
            raise RuntimeError(msg)
        last = i
