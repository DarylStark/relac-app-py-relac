"""Module with a Theme class."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal


@dataclass
class RelacTheme:
    """Metadata class for a Relac Theme."""

    name: str
    source_dir: Path
    index_template: str
    static_folder: Path | None = None
    index_pages: dict[
        Literal[
            'books',
            'book_locations',
            'works',
            'work_editions',
            'contributors',
            'characters',
            'locations',
            'labels',
            'collections',
            'lists',
            'owners',
            'series',
            'reading_sessions',
            'reading_challenges',
            'settings',
        ],
        str,
    ] = field(default_factory=dict)
    resource_pages: dict[
        Literal[
            'book',
            'book_location',
            'book_owner',
            'work',
            'contributor',
            'label',
            'work_edition',
            'collection',
            'list',
            'owner',
            'series',
            'reading_session',
            'reading_challenge',
            'literary_analysis',
            'literary_analysis_locations',
            'literary_analysis_characters',
            'literary_analysis_motifs',
            'literary_analysis_chapter',
            'literary_analysis_quotes',
            'location',
            'character',
        ],
        str,
    ] = field(default_factory=dict)
