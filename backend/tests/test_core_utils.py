import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
	sys.path.append(str(PROJECT_ROOT))

from core import utils


def test_truncate_text_preserves_short_input():
	sample = "cloud console manager"
	assert utils.truncate_text(sample, max_length=50) == sample


def test_truncate_text_shrinks_long_input():
	text = "a" * 120
	result = utils.truncate_text(text, max_length=20)
	assert result.endswith("...")
	assert len(result) == 20


def test_ensure_directory_exists(tmp_path):
	target = tmp_path / "nested" / "dir"
	created = utils.ensure_directory_exists(target)
	assert created.exists()
	assert created.is_dir()


def test_safe_delete_file_handles_missing(tmp_path):
	target = tmp_path / "ghost.txt"
	assert utils.safe_delete_file(target) is False


def test_safe_delete_file_removes_existing(tmp_path):
	target = tmp_path / "event.log"
	target.write_text("demo")
	assert utils.safe_delete_file(target) is True
	assert target.exists() is False
