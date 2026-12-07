"""Oczekiwane wartości pochodzą z data/manifest.json i data/README.md."""
import shutil

import pytest

from spamclf import io


def test_counts_and_labels():
    train, validation = io.load_verified()
    assert train.label.value_counts().to_dict() == {"ham": 120, "spam": 60}
    assert validation.label.value_counts().to_dict() == {"ham": 40, "spam": 20}
    assert not set(train.message_id) & set(validation.message_id)


def test_changed_byte_stops_the_run(tmp_path):
    shutil.copytree(io.DATA_DIR, tmp_path / "data")
    with open(tmp_path / "data" / "train.csv", "ab") as handle:
        handle.write(b" ")
    with pytest.raises(io.DataError):
        io.load_verified(tmp_path / "data")
