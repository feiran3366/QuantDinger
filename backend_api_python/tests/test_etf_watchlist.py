"""Tests for ETF watchlist support: normalize_cn_code ETF prefixes and smartbox filter."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-unit-tests")
os.environ.setdefault("ADMIN_USER", "testadmin")
os.environ.setdefault("ADMIN_PASSWORD", "testpass123")
os.environ.setdefault("TQDM_DISABLE", "1")

import tempfile

_TEST_DATA_DIR = tempfile.mkdtemp(prefix="axiquant_test_etf_wl_")
os.environ.setdefault("AXIQUANT_DATA_DIR", _TEST_DATA_DIR)

from app.data_sources.tencent import normalize_cn_code


def test_normalize_cn_sh_etf():
    """Shanghai ETF codes (5xxxxx) should map to SH prefix, not SZ."""
    assert normalize_cn_code("510300") == "SH510300"
    assert normalize_cn_code("512000") == "SH512000"


def test_normalize_cn_sz_etf():
    """Shenzhen ETF codes (1xxxxx) should map to SZ prefix."""
    assert normalize_cn_code("159915") == "SZ159915"
    assert normalize_cn_code("159901") == "SZ159901"


def test_normalize_cn_existing_a_stock():
    """Existing A-share mappings must remain unchanged."""
    assert normalize_cn_code("600519") == "SH600519"
    assert normalize_cn_code("000001") == "SZ000001"
    assert normalize_cn_code("300750") == "SZ300750"


def test_normalize_cn_suffixed_codes():
    """Codes with .SH/.SS/.SZ suffixes still work correctly."""
    assert normalize_cn_code("510300.SH") == "SH510300"
    assert normalize_cn_code("510300.SS") == "SH510300"
    assert normalize_cn_code("159915.SZ") == "SZ159915"


def test_normalize_cn_edge_cases():
    """Empty/None/invalid inputs return unchanged."""
    assert normalize_cn_code("") == ""
    assert normalize_cn_code(None) == ""
    assert normalize_cn_code("ABC") == "ABC"


from app.routes.market import _tencent_smartbox_search


def test_smartbox_filter_accepts_etf():
    """_tencent_smartbox_search should accept stype='ETF' for CNStock market."""
    import inspect
    source = inspect.getsource(_tencent_smartbox_search)
    assert "'GP-A'" in source or '"GP-A"' in source
    assert "'ETF'" in source or '"ETF"' in source
