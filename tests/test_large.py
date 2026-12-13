"""Changes 034 and 036: ProntoView writes the contract's large fixture itself, from the recipe its own kit records, in
the kit's example vocabulary."""
import copy
import gzip

import pytest

from prontoview import cli, large
from prontoview.contract import Contract


def test_the_large_fixture_written_here_matches_the_kit(pinned, tmp_path):
    told = large.write(tmp_path, pinned)
    assert told['sha256'] == pinned.expectations['large']['sha256']
    with gzip.open(tmp_path / 'large.nt.gz', 'rt') as f:
        assert sum(1 for _ in f) == pinned.expectations['large']['triples']


def test_a_planted_change_to_the_recipe_is_refused(pinned, tmp_path, monkeypatch):
    real = large.lines
    monkeypatch.setattr(large, 'lines', lambda recipe, vocabulary: real(dict(recipe, chapters=recipe['chapters'] - 1), vocabulary))
    with pytest.raises(ValueError, match='does not match'):
        large.write(tmp_path, pinned)
    assert not (tmp_path / 'large.nt.gz').exists()
