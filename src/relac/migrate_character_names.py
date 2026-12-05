"""Migrate legacy character names in a YAML project."""

import argparse
from io import StringIO
from pathlib import Path

from ruamel.yaml import YAML

from relac.model import split_character_name
from relac.yaml_repo_loader import YamlRepoLoader


def migrate_character_names(project_path: Path) -> int:
    """Rewrite legacy character names in project YAML files."""
    changed_files = 0
    for path in YamlRepoLoader(project_path).discover_files():
        yaml = YAML()
        documents = list(yaml.load_all(path.read_text(encoding='utf-8')))
        changed = False
        for document in documents:
            if not isinstance(document, dict):
                continue
            for key, character in document.items():
                if (
                    not isinstance(key, str)
                    or not key.startswith('character.')
                    or not isinstance(character, dict)
                    or 'name' not in character
                ):
                    continue
                if (
                    not isinstance(character['name'], str)
                    or 'first_name' in character
                    or 'last_name' in character
                ):
                    raise ValueError(f'Cannot migrate {key} in {path}')
                first_name, last_name = split_character_name(
                    character.pop('name')
                )
                character['first_name'] = first_name
                if last_name is not None:
                    character['last_name'] = last_name
                changed = True
        if changed:
            yaml.explicit_start = len(documents) > 1
            output = StringIO()
            yaml.dump_all(documents, output)
            path.write_text(output.getvalue(), encoding='utf-8')
            changed_files += 1
    return changed_files


def main() -> None:
    """Run the opt-in migration."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project_path', type=Path)
    args = parser.parse_args()
    print(f'Migrated {migrate_character_names(args.project_path)} YAML files.')


if __name__ == '__main__':
    main()
