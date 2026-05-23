"""测试 paths.py"""
import os
import tempfile
from app.utils.paths import get_data_dir, get_db_path, ensure_data_dirs


def test_get_data_dir_from_env():
    with tempfile.TemporaryDirectory() as tmpdir:
        os.environ["AXIQUANT_DATA_DIR"] = tmpdir
        assert get_data_dir() == tmpdir
        os.environ.pop("AXIQUANT_DATA_DIR", None)


def test_get_db_path():
    with tempfile.TemporaryDirectory() as tmpdir:
        os.environ["AXIQUANT_DATA_DIR"] = tmpdir
        expected = os.path.join(tmpdir, "axiquant.duckdb")
        assert get_db_path() == expected
        os.environ.pop("AXIQUANT_DATA_DIR", None)


def test_ensure_data_dirs():
    with tempfile.TemporaryDirectory() as tmpdir:
        os.environ["AXIQUANT_DATA_DIR"] = tmpdir
        ensure_data_dirs()
        assert os.path.isdir(tmpdir)
        assert os.path.isdir(os.path.join(tmpdir, "logs"))
        assert os.path.isdir(os.path.join(tmpdir, "exports"))
        assert os.path.isdir(os.path.join(tmpdir, "uploads"))
        os.environ.pop("AXIQUANT_DATA_DIR", None)
