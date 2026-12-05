"""Tests for the character name migration."""

from pathlib import Path

import pytest
from ruamel.yaml import YAML

from relac.migrate_character_names import migrate_character_names


def test_migrate_character_names(tmp_path: Path) -> None:
    """Migrate multiple documents without touching other resources."""
    path = tmp_path / 'data.yml'
    path.write_text(
        '# Keep this comment\n'
        'character.one:\n  name: Jan van der Berg\n'
        'work.one:\n  name: Unchanged\n'
        '---\ncharacter.two:\n  name: Plato\n',
        encoding='utf-8',
    )
    assert migrate_character_names(tmp_path) == 1
    text = path.read_text(encoding='utf-8')
    documents = list(YAML(typ='safe').load_all(text))
    assert '# Keep this comment' in text
    assert documents[0]['character.one'] == {
        'first_name': 'Jan',
        'last_name': 'van der Berg',
    }
    assert documents[0]['work.one']['name'] == 'Unchanged'
    assert documents[1]['character.two'] == {'first_name': 'Plato'}
    assert migrate_character_names(tmp_path) == 0
    assert path.read_text(encoding='utf-8') == text


def test_migration_rejects_conflicting_fields(tmp_path: Path) -> None:
    """Never overwrite structured values during migration."""
    path = tmp_path / 'data.yml'
    original = 'character.one:\n  name: Old Name\n  first_name: New\n'
    path.write_text(original, encoding='utf-8')
    with pytest.raises(ValueError, match='character.one'):
        migrate_character_names(tmp_path)
    assert path.read_text(encoding='utf-8') == original
