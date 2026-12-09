"""Module with the models for the application."""

import statistics
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date, timedelta
from enum import Enum
from typing import ClassVar, Literal, override

from pydantic import (
    AnyHttpUrl,
    BaseModel,
    Field,
    computed_field,
    field_validator,
    model_validator,
)

from relac.data_helpers import (
    _code_to_language,
    _format_enum_label,
    _format_isbn,
)
from relac.exceptions import DoubleModelNameError

relac_models: dict[str, type[ResourceBase]] = {}


def register_model[TResource: ResourceBase](
    model_name: str,
) -> Callable[[type[TResource]], type[TResource]]:
    """Decorator to register a model for data."""

    def model_decorator(class_: type[TResource]) -> type[TResource]:
        if model_name in relac_models:
            raise DoubleModelNameError(model_name)
        relac_models[model_name] = class_
        return class_

    return model_decorator


class ResourceAvailability(Enum):
    """Availability for resources."""

    UNAVAILABLE = 'unavailable'
    AVAILABLE_DIRECT = 'available-direct'
    AVAILABLE_INDIRECT = 'available-indirect'
    AVAILABLE_TO_LOAN = 'available-to-loan'
    AVAILABLE_TO_BUY = 'available-to-buy'


def _aggregate_availability(
    owners: Iterable[Owner],
) -> ResourceAvailability:
    """Aggregate owner availability using owner type and access level."""
    owner_list = tuple(owners)

    if any(
        owner.owner_type == OwnerType.PERSON
        and owner.availability == Availability.DIRECTLY_AVAILABLE
        for owner in owner_list
    ):
        return ResourceAvailability.AVAILABLE_DIRECT
    if any(
        owner.owner_type == OwnerType.PERSON
        and owner.availability == Availability.INDIRECTLY_AVAILABLE
        for owner in owner_list
    ):
        return ResourceAvailability.AVAILABLE_INDIRECT
    if any(
        owner.owner_type == OwnerType.LIBRARY
        and owner.availability == Availability.DIRECTLY_AVAILABLE
        for owner in owner_list
    ):
        return ResourceAvailability.AVAILABLE_TO_LOAN
    if any(
        owner.owner_type == OwnerType.STORE
        and owner.availability == Availability.DIRECTLY_AVAILABLE
        for owner in owner_list
    ):
        return ResourceAvailability.AVAILABLE_TO_BUY

    return ResourceAvailability.UNAVAILABLE


@dataclass
class ResolvableField:
    """Field that can be resolved."""

    source_field: str
    destination_field: str
    type: Literal['many-to-many', 'one-to-many', 'one-to-none', 'many-to-none']
    populates_back: str | None = None


def search_detail(name: str, value: str | None) -> str:
    """Generate a search detail."""
    if value is None:
        return ''
    return f'{name}: {value}'


def search_detail_for_obj[T: BaseModel](
    name: str, field: str, obj: T | None
) -> str:
    """Create a search detail for a enum value."""
    if obj is None:
        return ''

    return search_detail(name, getattr(obj, field, ''))


def search_detail_for_obj_list[T: BaseModel](
    name: str, field: str, lst: list[T] | None
) -> str:
    """Create a search detail for a enum value."""
    if not lst:
        return ''

    values = [getattr(value, field) for value in lst]
    return search_detail(name, ', '.join(values))


def search_detail_for_str_list(name: str, lst: list[str] | None) -> str:
    """Create a search detail for a enum value."""
    if not lst:
        return ''
    return search_detail(name, ', '.join(lst))


def transformed_search_detail[T](
    name: str, value: T | None, transform: Callable[[T], str]
) -> str:
    """Transform a search detail."""
    if value is None:
        return ''
    return search_detail(name, transform(value))


def search_detail_for_enum[T: Enum](name: str, obj: T | None) -> str:
    """Create a search detail for a enum value."""
    if obj is None:
        return ''
    return transformed_search_detail(name, obj.value, _format_enum_label)


@dataclass
class SearchIndexData:
    """Class that contains search index data."""

    resource_type: str
    resource_id: str | None
    title: str
    details: list[str]
    search_terms: list[str] | None = None
    labels: list[str] | None = None

    extra_data: list[SearchIndexData] | None = None


@dataclass
class LintingFinding:
    """Class for a Linting Error."""

    id: str
    resource_id: str | None
    error: str


class Link(BaseModel):
    """A link with a title and URL."""

    title: str
    url: str
    link_type: str | None = None


class ResourceBase(BaseModel):
    """Base model for resources."""

    id: str | None = Field(default=None, exclude=False)
    links: list[Link] | None = None
    resource_linting_ignores: list[str] | None = None

    def get_linting_findings(
        self, use_ignores: bool = True
    ) -> list[LintingFinding]:
        """Get linting findings."""
        findings = self.linting_findings
        ignores = self.resource_linting_ignores or []
        return [
            finding
            for finding in findings
            if finding.id not in ignores or not use_ignores
        ]

    def get_neat_dump(self) -> dict:
        """Get a "neat" model dump."""
        return {
            'id': self.id,
            'links': [link.model_dump() for link in self.links or []],
        }

    @property
    def linting_findings(self) -> list[LintingFinding]:
        """Get linting findings for the model."""
        return []

    def _get_resource_type(self) -> str:
        """Get the resource type for this object."""
        return type(self).__name__

    def _get_title(self) -> str:
        """Get the title for this object."""
        fields = ('title', 'name')
        for field in fields:
            value = getattr(self, field, None)
            if value:
                return value
        return ''

    def _get_details(self) -> list[str]:
        """Get the details for this object."""
        return []

    def _get_search_terms(self) -> list[str] | None:
        """Get the search terms for this object."""
        return None

    def _get_label_names(self) -> list[str] | None:
        """Get the label names for this object."""
        return None

    def _get_extra_data(self) -> list[SearchIndexData] | None:
        """Get additional search entries for this object."""
        return None

    def get_search_index_data(self) -> SearchIndexData:
        """Build the data for the search index."""
        return SearchIndexData(
            resource_type=self._get_resource_type(),
            resource_id=self.id,
            title=self._get_title(),
            details=[detail for detail in self._get_details() if detail],
            search_terms=self._get_search_terms(),
            labels=self._get_label_names(),
            extra_data=self._get_extra_data(),
        )

    def __repr__(self) -> str:
        """The repr for this model."""
        return str(self)

    def __str__(self) -> str:
        """The str representation for this model."""
        return f'<{type(self).__name__}: "{self._get_title()}">'


class LabelledResource(ResourceBase):
    """Base model for labelled resources."""

    labels: list[str] = Field(default_factory=list)

    # Relation (real objects)
    label_objs: list[Label] = Field(default_factory=list, exclude=True)

    @override
    def _get_label_names(self) -> list[str]:
        """Get the label names for this object."""
        return [label.name for label in self.label_objs]


@register_model('relac')
class RelacConfig(ResourceBase):
    """Model for Relac configuration."""

    title: str
    owner: str | None = None
    dashboard_lists: list[str] | None = None
    dashboard_extra_loan_lists: list[str] | None = None
    linting_ignores: list[str] = []

    # Relation (real objects)
    owner_obj: Owner | None = Field(default=None, exclude=True)
    dashboard_extra_loan_lists_objs: list[Owner] = Field(
        default_factory=list, exclude=True
    )
    dashboard_lists_objs: list[ReadingList] = Field(
        default_factory=list, exclude=True
    )

    # Resolve definitions
    resolvable_fields: ClassVar[list[ResolvableField]] = [
        ResolvableField('owner', 'owner_obj', 'one-to-none'),
        ResolvableField(
            'dashboard_extra_loan_lists',
            'dashboard_extra_loan_lists_objs',
            'many-to-none',
        ),
        ResolvableField(
            'dashboard_lists', 'dashboard_lists_objs', 'many-to-none'
        ),
    ]


class ContributorState(Enum):
    """States for contributors."""

    UNSPECIFIED = 'unspecified'
    ALIVE = 'alive'
    DECEASED = 'deceased'


@register_model('contributor')
class Contributor(LabelledResource):
    """Model for a contributor."""

    name: str
    state: ContributorState = ContributorState.UNSPECIFIED
    birthdate: date | None = None
    deceased_date: date | None = None
    countries: list[str] = Field(default_factory=list)

    # Relation (real objects)
    work_objs: list[Work] = Field(default_factory=list, exclude=True)
    quote_objs: list[Quote] = Field(default_factory=list, exclude=True)
    illustrator_work_edition_objs: list[WorkEdition] = Field(
        default_factory=list, exclude=True
    )
    translator_work_edition_objs: list[WorkEdition] = Field(
        default_factory=list, exclude=True
    )

    # Resolve definitions
    resolvable_fields: ClassVar[list[ResolvableField]] = [
        ResolvableField(
            'labels', 'label_objs', 'many-to-many', 'contributor_objs'
        ),
    ]

    @override
    @property
    def linting_findings(self) -> list[LintingFinding]:
        """Get linting findings for the model."""
        rv = super().linting_findings

        # Find all WorkEditions with a `original` type
        if (
            self.deceased_date is not None
            and self.state != ContributorState.DECEASED
        ):
            rv.append(
                LintingFinding(
                    id='contributor-deceased-date-set-but-not-deceased',
                    resource_id=self.id,
                    error='Deceased date is set, but state is '
                    'not set to "deceased"',
                )
            )
        return rv

    @override
    def _get_details(self) -> list[str]:
        """Get the details for this object."""
        return [
            search_detail_for_obj_list('Works', 'title', self.work_objs),
            search_detail_for_obj_list('Books', 'title', self.book_objs),
        ]

    @property
    def book_objs(self) -> list[Book]:
        """Get unique books that contain this contributor's work."""
        books: list[Book] = []
        seen_ids: set[str] = set()
        seen_objects: set[int] = set()

        related_books = (
            book for work in self.work_objs for book in work.book_objs
        )
        edition_books = (
            book
            for work_edition in (
                self.illustrator_work_edition_objs
                + self.translator_work_edition_objs
            )
            for book in work_edition.book_objs
        )

        for book in (*related_books, *edition_books):
            object_id = id(book)
            if object_id in seen_objects or (
                book.id is not None and book.id in seen_ids
            ):
                continue
            books.append(book)
            seen_objects.add(object_id)
            if book.id is not None:
                seen_ids.add(book.id)

        return books

    @property
    def contributed_work_objs(self) -> list[Work]:
        """Get unique authored, illustrated, or translated works."""
        works = list(self.work_objs)
        works.extend(
            work_edition.work_obj
            for work_edition in (
                self.illustrator_work_edition_objs
                + self.translator_work_edition_objs
            )
            if work_edition.work_obj is not None
        )

        unique_works: list[Work] = []
        seen_ids: set[str] = set()
        seen_objects: set[int] = set()
        for work in works:
            object_id = id(work)
            if object_id in seen_objects or (
                work.id is not None and work.id in seen_ids
            ):
                continue
            unique_works.append(work)
            seen_objects.add(object_id)
            if work.id is not None:
                seen_ids.add(work.id)

        return unique_works

    def _get_works_with_specific_reading_state(
        self, reading_state: ReadingState
    ) -> list[Work]:
        return [
            work
            for work in self.work_objs
            if work.reading_state == reading_state
        ]

    @property
    def read_count(self) -> int:
        """Get the number of finished works by this contributor."""
        return len(
            self._get_works_with_specific_reading_state(ReadingState.FINISHED)
        )

    @property
    def reading_count(self) -> int:
        """Get the number of works being read by this contributor."""
        return len(
            self._get_works_with_specific_reading_state(ReadingState.READING)
        )

    @property
    def paused_count(self) -> int:
        """Get the number of paused works by this contributor."""
        return len(
            self._get_works_with_specific_reading_state(ReadingState.PAUSED)
        )

    @property
    def dnf_count(self) -> int:
        """Get the number of unfinished works by this contributor."""
        return len(
            self._get_works_with_specific_reading_state(
                ReadingState.DID_NOT_FINISH
            )
        )

    @property
    def not_read_count(self) -> int:
        """Get the number of unread works by this contributor."""
        return len(
            self._get_works_with_specific_reading_state(ReadingState.NOT_READ)
        )

    @property
    def read_percentage(self) -> float:
        """Get the percentage of this contributor's works that are finished."""
        if not self.work_objs:
            return 0.0

        return self.read_count / len(self.work_objs) * 100

    @property
    def rating(self) -> float | None:
        """Get the rating for this Contributor based on its works."""
        """Get the average rating for this book."""
        ratings = [rs_obj.rating for rs_obj in self.work_objs if rs_obj.rating]
        if not ratings:
            return None
        return statistics.mean(ratings)


class WorkType(Enum):
    """Work types."""

    UNSPECIFIED = 'unspecified'
    LITERARY_FICTION = 'literary-fiction'
    GENRE_FICTION = 'genre-fiction'
    ACADEMIC = 'academic'
    MEMOIR = 'memoir'
    POETRY = 'poetry'
    EASSY = 'essay'


class WorkStructure(Enum):
    """Work structures."""

    UNSPECIFIED = 'unspecified'
    NOVEL = 'novel'
    SHORT_STORY = 'short-story'
    ESSAY = 'essay'
    TEXTBOOK = 'textbook'
    MANUAL = 'manual'


class WorkChronology(Enum):
    """Work chronology."""

    LINEAR = 'linear'
    NON_LINEAR = 'non-linear'
    FRAMED = 'framed'
    DUAL_TIMELINE = 'dual-timeline'


class WorkPacing(Enum):
    """Work pacing."""

    GRADUAL_BUILD = 'gradual-build'
    FAST_PACED = 'fast-paced'
    IN_MEDIA_RES = 'in-media-res'
    CYCLICAL = 'cyclical'
    CONTEMPLATIVE = 'contemplative'
    FRONT_LOADED = 'front-loaded'


class StoryStructure(BaseModel):
    """Structure for the literary work."""

    chronology: WorkChronology
    pacing: WorkPacing


@register_model('location')
class Location(ResourceBase):
    """Model for a location."""

    name: str
    country: str | None = None
    description: str | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)

    # Relation (real objects)
    work_objs: list[Work] = Field(default_factory=list, exclude=True)

    @model_validator(mode='after')
    def validate_coordinate_pair(self) -> Location:
        """Require latitude and longitude to be specified together."""
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError(
                'latitude and longitude must be specified together'
            )
        return self

    @override
    def _get_details(self) -> list[str]:
        """Get the details for this object."""
        return [
            search_detail('Country', self.country),
            search_detail('Description', self.description),
            search_detail_for_obj_list('Works', 'title', self.work_objs),
        ]


class StorySetting(BaseModel):
    """The setting for a story."""

    time_period: str | None = None
    locations: list[str] | None = None

    # Relation (real objects)
    location_objs: list[Location] = Field(default_factory=list, exclude=True)

    resolvable_fields: ClassVar[list[ResolvableField]] = [
        ResolvableField(
            'locations', 'location_objs', 'many-to-many', 'work_objs'
        )
    ]


def split_character_name(name: str) -> tuple[str, str | None]:
    """Split a legacy name into a first name and the remaining surname."""
    parts = name.strip().split(maxsplit=1)
    if not parts:
        return '', None
    return parts[0], parts[1] if len(parts) > 1 else None


@register_model('character')
class Character(ResourceBase):
    """A character in a story."""

    first_name: str
    middle_names: str | None = None
    patronymic: str | None = None
    surname_prefix: str | None = None
    last_name: str | None = None
    maiden_name: str | None = None
    titles: list[str] = Field(default_factory=list)
    nicknames: list[str] = Field(default_factory=list)
    birthdate: date | None = None
    birthplace: str | None = None
    birthcountry: str | None = None
    deceased_date: date | None = None
    description: str | None = None

    # Relation (real objects)
    work_objs: list[Work] = Field(default_factory=list, exclude=True)
    quote_objs: list[Quote] = Field(default_factory=list, exclude=True)

    @model_validator(mode='before')
    @classmethod
    def _migrate_legacy_name(cls, data: object) -> object:
        """Accept legacy names without overwriting structured fields."""
        if (
            isinstance(data, dict)
            and isinstance(data.get('name'), str)
            and 'first_name' not in data
            and 'last_name' not in data
        ):
            data = data.copy()
            first_name, last_name = split_character_name(data.pop('name'))
            data['first_name'] = first_name
            if last_name is not None:
                data['last_name'] = last_name
        return data

    @computed_field
    @property
    def full_name(self) -> str:
        """Construct the character's display name."""
        parts = [
            *self.titles,
            self.first_name,
            self.middle_names,
            self.patronymic,
            self.surname_prefix,
            self.last_name,
        ]
        return ' '.join(
            ' '.join(part.split()) for part in parts if part and part.strip()
        )

    @computed_field
    @property
    def formal_name(self) -> str:
        """Construct the character's formal address."""
        if self.patronymic and self.patronymic.strip():
            parts = [self.first_name, self.patronymic]
        elif self.last_name and self.last_name.strip():
            parts = [
                self.titles[0] if self.titles else None,
                self.surname_prefix,
                self.last_name,
            ]
        else:
            parts = [self.first_name]
        return ' '.join(
            ' '.join(part.split()) for part in parts if part and part.strip()
        )

    @override
    def _get_title(self) -> str:
        """Get the character's display name for search."""
        return self.full_name

    @override
    def _get_details(self) -> list[str]:
        """Get the details for this object."""
        return [
            search_detail_for_str_list('Nicknames', self.nicknames),
            search_detail('Maiden name', self.maiden_name),
            search_detail('Birthplace', self.birthplace),
            search_detail('Birth country', self.birthcountry),
            search_detail_for_obj_list('Works', 'title', self.work_objs),
        ]

    def _get_works_with_specific_reading_state(
        self, reading_state: ReadingState
    ) -> list[Work]:
        return [
            work
            for work in self.work_objs
            if work.reading_state == reading_state
        ]

    @property
    def work_character_objs(self) -> list[WorkCharacter]:
        """Get all Work Character objects for this character."""
        rv: list[WorkCharacter] = list()
        for work_obj in self.work_objs:
            rv.extend(
                [
                    character
                    for character in work_obj.characters
                    if character.character_obj == self
                ]
            )
        return rv


class CharacterRole(Enum):
    """Roles for characters."""

    PROTAGONIST = 'protagonist'
    ANTAGONIST = 'antagonist'
    DEUTERAGONIST = 'deuteragonist'
    TRITAGONIST = 'tritagonist'
    MENTOR = 'mentor'
    FOIL = 'foil'
    LOVE_INTEREST = 'love-interest'
    CONFIDANT = 'confidant'


class StoryArc(Enum):
    """Story arcs for characters."""

    POSITIVE_CHANGE = 'positive-change'
    TRAGIC_FALL = 'tragic-fall'
    FLAT = 'flat'


class WorkCharacter(BaseModel):
    """A character appearing in a work."""

    character: str
    roles: list[CharacterRole] = Field(default_factory=list)
    note: str | None = None
    story_arc: StoryArc | None = None

    # Relation (real objects)
    character_obj: Character | None = Field(default=None, exclude=True)
    work_obj: Work | None = Field(default=None, exclude=True)

    # Resolve definitions
    resolvable_fields: ClassVar[list[ResolvableField]] = [
        ResolvableField(
            'character', 'character_obj', 'one-to-many', 'work_objs'
        )
    ]
    resolvable_parent_fields: ClassVar[tuple[str, ...]] = ('work_obj',)


class ChapterAnalysis(BaseModel):
    """Analysis for a chapter."""

    number: int
    end_number: int | None = None
    part: int | None = None
    title: str | None = None
    summary: str | None = None
    analysis: str | None = None

    @model_validator(mode='after')
    def validate_chapter_range(self) -> ChapterAnalysis:
        """Ensure a chapter range ends at or after its first chapter."""
        if self.end_number is not None and self.end_number < self.number:
            raise ValueError(
                'end_number must be greater than or equal to number'
            )
        return self

    @property
    def last_number(self) -> int:
        """Get the final chapter number covered by this entry."""
        return self.end_number if self.end_number is not None else self.number

    @property
    def page_id(self) -> str:
        """Get a page identifier that distinguishes chapters across parts."""
        if self.part is None:
            return str(self.number)
        return f'part-{self.part}.chapter-{self.number}'


@dataclass
class ChapterAnalysisPage:
    """A rendered page containing analysis entries for one chapter span."""

    part: int | None
    part_title: str | None
    start_number: int
    end_number: int
    entries: list[ChapterAnalysis]

    @property
    def page_id(self) -> str:
        """Get a stable page identifier for this chapter span."""
        if self.start_number == self.end_number:
            if self.part is None:
                return str(self.start_number)
            return f'part-{self.part}.chapter-{self.start_number}'
        prefix = f'part-{self.part}.' if self.part is not None else ''
        return f'{prefix}chapters-{self.start_number}-{self.end_number}'

    @property
    def label(self) -> str:
        """Get the display label for this chapter span."""
        chapter_label = self.chapter_label
        if self.part is not None:
            part_label = self.part_title or f'Part {self.part}'
            return f'{part_label}: {chapter_label}'
        return chapter_label

    @property
    def chapter_label(self) -> str:
        """Get the chapter span label without its part name."""
        if self.start_number == self.end_number:
            title = next(
                (entry.title for entry in self.entries if entry.title), None
            )
            chapter_label = (
                f'{self.start_number}. {title}'
                if title
                else f'Chapter {self.start_number}'
            )
        else:
            chapter_label = f'Chapters {self.start_number}-{self.end_number}'
        return chapter_label

    @property
    def summary_entries(self) -> list[ChapterAnalysis]:
        """Get entries on this page that contain a summary."""
        return [entry for entry in self.entries if entry.summary]

    @property
    def analysis_entries(self) -> list[ChapterAnalysis]:
        """Get entries on this page that contain an analysis."""
        return [entry for entry in self.entries if entry.analysis]

    @property
    def has_summary(self) -> bool:
        """Whether this page contains any summary text."""
        return bool(self.summary_entries)

    @property
    def has_analysis(self) -> bool:
        """Whether this page contains any analysis text."""
        return bool(self.analysis_entries)

    @staticmethod
    def content_label(entry: ChapterAnalysis) -> str:
        """Get a label for one content entry on a combined page."""
        if entry.end_number is not None and entry.end_number > entry.number:
            return f'Chapters {entry.number}-{entry.end_number}'
        if entry.title:
            return f'{entry.number}. {entry.title}'
        return f'Chapter {entry.number}'


@register_model('quote')
class Quote(ResourceBase):
    """A quote from a contributor."""

    quote: str
    contributor: str
    quote_date: date | None = None
    character: str | None = None
    work: str | None = None

    # Relation (real objects)
    contributor_obj: Contributor | None = Field(default=None, exclude=True)
    character_obj: Character | None = Field(default=None, exclude=True)
    work_obj: Work | None = Field(default=None, exclude=True)

    # Resolve definitions
    resolvable_fields: ClassVar[list[ResolvableField]] = [
        ResolvableField(
            'contributor', 'contributor_obj', 'one-to-many', 'quote_objs'
        ),
        ResolvableField(
            'character', 'character_obj', 'one-to-many', 'quote_objs'
        ),
        ResolvableField(
            'work',
            'work_obj',
            'one-to-many',
            'quote_objs',
        ),
    ]


class MotifType(Enum):
    """Types of motif."""

    LEITMOTIV = 'leitmotiv'
    SITUATION = 'situation'
    THEMATIC = 'thematic'


class Motif(BaseModel):
    """A motif for a work."""

    name: str
    motif_type: MotifType
    symbolizes: str | None = None
    description: str | None = None


class Perspective(Enum):
    """Perspectives for a story."""

    FIRST_PERSON = 'first-person'
    THIRD_PERSON_LIMITED = 'third-person-limited'
    THIRD_PERSON_OMNISCENT = 'third-person-omniscent'
    MULTIPLE_POV = 'multiple-pov'


class Narrator(BaseModel):
    """Model for a narrator."""

    perspective: Perspective
    character: str | None = None
    reliable: bool | None = None

    # Relation (real objects)
    character_obj: Character | None = Field(default=None, exclude=True)

    resolvable_fields: ClassVar[list[ResolvableField]] = [
        ResolvableField('character', 'character_obj', 'one-to-none')
    ]


class PrimaryGenre(Enum):
    """Enum for the primary genre of a work."""

    CRIME_THRILLER = 'crime_thriller'
    LITERARY_FICTION = 'literary_fiction'
    SCI_FI_FANTASY = 'sci_fi_fantasy'
    HORROR = 'horror'
    HISTORICAL = 'historical'
    NON_FICTION = 'non_fiction'


class GenreClassification(BaseModel):
    """Classifications for genre's."""

    primary: PrimaryGenre
    subgenres: list[str] = Field(default_factory=list)


class WorkPart(BaseModel):
    """A titled part of a work."""

    number: int
    title: str


@register_model('work')
class Work(LabelledResource):
    """Model for a work."""

    title: str
    authors: list[str]
    work_type: WorkType | None = None
    work_structure: WorkStructure | None = None
    premise: str | None = None
    genre: GenreClassification | None = None
    work_summary: str | None = None
    work_analysis: str | None = None
    structure: StoryStructure | None = None
    setting: StorySetting | None = None
    parts: list[WorkPart] = Field(default_factory=list)
    characters: list[WorkCharacter] = Field(default_factory=list)
    character_note: str | None = None
    chapters: list[ChapterAnalysis] = Field(default_factory=list)
    quotes: list[str] = Field(default_factory=list)
    motifs: list[Motif] = Field(default_factory=list)
    narrator: Narrator | None = None

    @model_validator(mode='before')
    @classmethod
    def _migrate_legacy_narrator_notes(cls, data: object) -> object:
        """Move legacy narrator notes to the work's character note."""
        if not isinstance(data, dict):
            return data

        narrator = data.get('narrator')
        if not isinstance(narrator, dict) or 'notes' not in narrator:
            return data

        data = data.copy()
        narrator = narrator.copy()
        legacy_notes = narrator.pop('notes')
        data['narrator'] = narrator

        if legacy_notes is None:
            return data

        character_note = data.get('character_note')
        if character_note is not None and character_note != legacy_notes:
            raise ValueError(
                'Conflicting values for character_note and narrator.notes.'
            )

        data['character_note'] = legacy_notes
        return data

    # Relation (real objects)
    author_objs: list[Contributor] = Field(default_factory=list, exclude=True)
    edition_objs: list[WorkEdition] = Field(default_factory=list, exclude=True)
    series_objs: list[Series] = Field(default_factory=list, exclude=True)
    quote_objs: list[Quote] = Field(default_factory=list, exclude=True)

    # Resolve definitions
    resolvable_fields: ClassVar[list[ResolvableField]] = [
        ResolvableField('labels', 'label_objs', 'many-to-many', 'work_objs'),
        ResolvableField('authors', 'author_objs', 'many-to-many', 'work_objs'),
        ResolvableField('quotes', 'quote_objs', 'many-to-many'),
    ]
    resolvable_children: ClassVar[tuple[str, ...]] = (
        'characters',
        'narrator',
        'setting',
    )

    @property
    def original_edition(self) -> WorkEdition | None:
        """Get the original edition of this Work."""
        originals = [
            edition
            for edition in self.edition_objs
            if edition.edition_type == WorkEditionType.ORIGINAL
        ]
        if len(originals) == 1:
            return originals[0]
        return None

    @override
    @property
    def linting_findings(self) -> list[LintingFinding]:
        """Get linting findings for the model."""
        rv = super().linting_findings

        originals = [
            edition
            for edition in self.edition_objs
            if edition.edition_type == WorkEditionType.ORIGINAL
        ]

        # Find all WorkEditions with a `original` type
        if len(originals) != 1:
            rv.append(
                LintingFinding(
                    id='work-no-original-edition',
                    resource_id=self.id,
                    error='No "original" work edition created',
                )
            )
        else:
            original = originals[0]
            if original.title != self.title:
                rv.append(
                    LintingFinding(
                        id='work-original-different-title',
                        resource_id=self.id,
                        error='The "original" work edition has a '
                        f'different title: "{original.title}"',
                    )
                )
        return rv

    @override
    def _get_details(self) -> list[str]:
        """Get the details for this object."""
        rv = [
            search_detail_for_obj_list('Authors', 'name', self.author_objs),
            search_detail_for_enum('Structure', self.work_structure),
            search_detail_for_enum('Category', self.work_type),
            search_detail_for_obj_list('Editions', 'title', self.edition_objs),
        ]

        if self.genre:
            genres = [
                _format_enum_label(self.genre.primary.value.replace('_', '-')),
                *self.genre.subgenres,
            ]
            rv.append(search_detail('Genres', ', '.join(genres)))

        return rv

    @override
    def _get_extra_data(self) -> list[SearchIndexData] | None:
        """Get titled chapter entries associated with this work."""
        if self.id is None:
            return None

        return [
            SearchIndexData(
                resource_type='Chapter',
                resource_id=(
                    f'literary_analysis_chapter.{self.id}.{chapter_page.page_id}'
                ),
                title=chapter_page.label,
                details=[search_detail('Work', self.title)],
                search_terms=[self.title],
            )
            for chapter_page in self.chapter_pages
            if chapter_page.start_number != chapter_page.end_number
            or any(entry.title for entry in chapter_page.entries)
        ]

    @property
    def chapter_pages(self) -> list[ChapterAnalysisPage]:
        """Combine overlapping chapter entries into rendered pages."""
        indexed_chapters = list(enumerate(self.chapters))
        ranged_chapters = sorted(
            (
                (index, chapter)
                for index, chapter in indexed_chapters
                if chapter.last_number > chapter.number
            ),
            key=lambda item: (
                item[1].part is not None,
                item[1].part or 0,
                item[1].number,
            ),
        )

        range_groups: list[tuple[int | None, int, int]] = []
        for _, chapter in ranged_chapters:
            if (
                range_groups
                and range_groups[-1][0] == chapter.part
                and chapter.number <= range_groups[-1][2]
            ):
                part, start_number, end_number = range_groups[-1]
                range_groups[-1] = (
                    part,
                    start_number,
                    max(end_number, chapter.last_number),
                )
            else:
                range_groups.append(
                    (chapter.part, chapter.number, chapter.last_number)
                )

        page_entries: list[tuple[int, ChapterAnalysisPage]] = []
        assigned_indices: set[int] = set()
        for part, start_number, end_number in range_groups:
            indexed_entries = [
                (index, chapter)
                for index, chapter in indexed_chapters
                if chapter.part == part
                and start_number <= chapter.number <= end_number
                and chapter.last_number >= start_number
            ]
            entry_indices = [index for index, _ in indexed_entries]
            assigned_indices.update(entry_indices)
            page_entries.append(
                (
                    min(entry_indices),
                    ChapterAnalysisPage(
                        part,
                        self.get_part_title(part),
                        start_number,
                        end_number,
                        [chapter for _, chapter in indexed_entries],
                    ),
                )
            )

        remaining_by_chapter: dict[
            tuple[int | None, int], list[tuple[int, ChapterAnalysis]]
        ] = {}
        for index, chapter in indexed_chapters:
            if index not in assigned_indices:
                remaining_by_chapter.setdefault(
                    (chapter.part, chapter.number), []
                ).append((index, chapter))

        for (part, number), indexed_entries in remaining_by_chapter.items():
            page_entries.append(
                (
                    indexed_entries[0][0],
                    ChapterAnalysisPage(
                        part,
                        self.get_part_title(part),
                        number,
                        number,
                        [chapter for _, chapter in indexed_entries],
                    ),
                )
            )

        ordered_pages = sorted(
            page_entries,
            key=lambda item: (
                item[1].part is not None,
                item[1].part or 0,
                item[1].start_number,
                item[0],
            ),
        )
        return [chapter_page for _, chapter_page in ordered_pages]

    def get_part_title(self, number: int | None) -> str | None:
        """Get the title for a numbered part, if one has been defined."""
        if number is None:
            return None
        return next(
            (part.title for part in self.parts if part.number == number),
            None,
        )

    def get_part_label(self, number: int) -> str:
        """Get a part title or its numbered fallback label."""
        return self.get_part_title(number) or f'Part {number}'

    # Properties
    @property
    def book_objs(self) -> list[Book]:
        """Get unique books that contain an edition of this work."""
        books: list[Book] = []
        seen_ids: set[str] = set()
        for edition in self.edition_objs:
            for book in edition.book_objs:
                if book.id is not None and book.id in seen_ids:
                    continue
                books.append(book)
                if book.id is not None:
                    seen_ids.add(book.id)
        return books

    @property
    def availability(self) -> ResourceAvailability:
        """Get the availability for this edition."""
        return _aggregate_availability(
            owner
            for book in self.book_objs
            for owner in book.availability_owner_objs
        )

    @property
    def reading_state(self) -> ReadingState:
        """Property for reading states."""
        if any(
            edition.reading_state == ReadingState.FINISHED
            for edition in self.edition_objs
            if edition.edition_type != WorkEditionType.ABRIDGED
        ):
            return ReadingState.FINISHED

        if any(
            edition.reading_state == ReadingState.READING
            for edition in self.edition_objs
            if edition.edition_type != WorkEditionType.ABRIDGED
        ):
            return ReadingState.READING

        if any(
            edition.reading_state == ReadingState.PAUSED
            for edition in self.edition_objs
            if edition.edition_type != WorkEditionType.ABRIDGED
        ):
            return ReadingState.PAUSED

        if any(
            edition.reading_state == ReadingState.DID_NOT_FINISH
            for edition in self.edition_objs
            if edition.edition_type != WorkEditionType.ABRIDGED
        ):
            return ReadingState.DID_NOT_FINISH

        return ReadingState.NOT_READ

    @property
    def reading_session_objs(self) -> list[ReadingSession]:
        """Get reading sessions from all editions of this work."""
        return [
            reading_session
            for edition in self.edition_objs
            for reading_session in edition.reading_session_objs
        ]

    @property
    def finished_reading_session_count(self) -> int:
        """Get the number of finished reading sessions for this work."""
        return sum(
            reading_session.state == ReadingState.FINISHED
            for reading_session in self.reading_session_objs
        )

    @property
    def rating(self) -> float | None:
        """Get the average rating for this work."""
        ratings = [
            rs_obj.rating for rs_obj in self.edition_objs if rs_obj.rating
        ]
        if not ratings:
            return None
        return statistics.mean(ratings)


class WorkEditionType(Enum):
    """Work edition types."""

    UNSPECIFIED = 'unspecified'
    ORIGINAL = 'original'
    TRANSLATION = 'translation'
    REVISED = 'revised'  # Revised version
    UNCUT = 'uncut'  # Version without edit
    ABRIDGED = 'abridged'  # Summarized of simplified text
    ABRIGED = 'abridged'
    ANNOTATED = 'annotated'  # With study notes

    @classmethod
    def _missing_(cls, value: object) -> WorkEditionType | None:
        if value == 'abriged':
            return cls.ABRIDGED
        return None


@register_model('work_edition')
class WorkEdition(LabelledResource):
    """A edition for a work."""

    title: str
    work: str
    release_date: date | None = None
    edition_type: WorkEditionType = WorkEditionType.UNSPECIFIED
    language: str | None = None
    illustrators: list[str] | None = None
    translators: list[str] | None = None

    # Relations (real objects)
    work_obj: Work | None = Field(default=None, exclude=True)
    book_objs: list[Book] = Field(default_factory=list, exclude=True)
    reading_session_objs: list[ReadingSession] = Field(
        default_factory=list, exclude=True
    )
    illustrator_objs: list[Contributor] = Field(
        default_factory=list, exclude=True
    )
    translator_objs: list[Contributor] = Field(
        default_factory=list, exclude=True
    )

    # Resolve definitions
    resolvable_fields: ClassVar[list[ResolvableField]] = [
        ResolvableField(
            'labels', 'label_objs', 'many-to-many', 'work_edition_objs'
        ),
        ResolvableField('work', 'work_obj', 'one-to-many', 'edition_objs'),
        ResolvableField(
            'illustrators',
            'illustrator_objs',
            'many-to-many',
            'illustrator_work_edition_objs',
        ),
        ResolvableField(
            'translators',
            'translator_objs',
            'many-to-many',
            'translator_work_edition_objs',
        ),
    ]

    @override
    @property
    def linting_findings(self) -> list[LintingFinding]:
        """Get linting findings for the model."""
        rv = super().linting_findings

        if (
            self.edition_type == WorkEditionType.TRANSLATION
            and len(self.translator_objs) == 0
        ):
            rv.append(
                LintingFinding(
                    id='work-edition-translation-without-translators',
                    resource_id=self.id,
                    error='Work is a translation but no translators '
                    'are configured',
                )
            )
        return rv

    @override
    def _get_resource_type(self) -> str:
        """Get the resource type for this object."""
        return 'Edition'

    @override
    def _get_details(self) -> list[str]:
        """Get the details for this object."""
        return [
            search_detail_for_obj('Work', 'title', self.work_obj),
            search_detail(
                'Release date',
                str(self.release_date) if self.release_date else None,
            ),
            transformed_search_detail(
                'Language', self.language, _code_to_language
            ),
            search_detail_for_enum('Type', self.edition_type),
            search_detail_for_obj_list('Books', 'title', self.book_objs),
        ]

    # Properties
    @property
    def availability(self) -> ResourceAvailability:
        """Get the availability for this edition."""
        return _aggregate_availability(
            owner
            for book in self.book_objs
            for owner in book.availability_owner_objs
        )

    @property
    def reading_state(self) -> ReadingState:
        """Property for reading states."""
        if any(
            reading_session.state == ReadingState.FINISHED
            for reading_session in self.reading_session_objs
        ):
            return ReadingState.FINISHED

        if any(
            reading_session.state == ReadingState.READING
            for reading_session in self.reading_session_objs
        ):
            return ReadingState.READING

        if any(
            reading_session.state == ReadingState.PAUSED
            for reading_session in self.reading_session_objs
        ):
            return ReadingState.PAUSED

        if any(
            reading_session.state == ReadingState.DID_NOT_FINISH
            for reading_session in self.reading_session_objs
        ):
            return ReadingState.DID_NOT_FINISH

        return ReadingState.NOT_READ

    @property
    def finished_reading_session_count(self) -> int:
        """Get the number of finished reading sessions for this edition."""
        return sum(
            reading_session.state == ReadingState.FINISHED
            for reading_session in self.reading_session_objs
        )

    @property
    def authors(self) -> list[Contributor]:
        """Retrieve the authors for this WorkEdition."""
        if not self.work_obj:
            return []
        return self.work_obj.author_objs

    @property
    def rating(self) -> float | None:
        """Get the average rating for this work edition."""
        ratings = [
            rs_obj.work_rating.rating
            for rs_obj in self.reading_session_objs
            if rs_obj.work_rating
        ]
        if not ratings:
            return None
        return statistics.mean(ratings)


@register_model('collection')
class BookCollection(LabelledResource):
    """A collection of books."""

    name: str
    books: list[str] = Field(default_factory=list)
    description: str | None = None

    # Relations (real objects)
    book_objs: list[Book] = Field(default_factory=list, exclude=True)

    resolvable_fields: ClassVar[list[ResolvableField]] = [
        ResolvableField(
            'labels', 'label_objs', 'many-to-many', 'book_collection_objs'
        ),
        ResolvableField(
            'books', 'book_objs', 'many-to-many', 'collection_objs'
        ),
    ]

    @override
    def _get_resource_type(self) -> str:
        """Get the resource type for this object."""
        return 'Collection'

    @override
    def _get_details(self) -> list[str]:
        """Get the details for this object."""
        return [
            search_detail_for_obj_list('Books', 'title', self.book_objs),
        ]

    def owned_percentage(self, owner: Owner | None) -> float:
        """Get the percentage of books owned by the specified owner."""
        if not self.book_objs:
            return 0.0

        owned_count = sum(
            book.is_owned_by_owner(owner) for book in self.book_objs
        )
        return owned_count / len(self.book_objs) * 100

    @property
    def rating(self) -> float | None:
        """Get the average rating for this work."""
        ratings = [rs_obj.rating for rs_obj in self.book_objs if rs_obj.rating]
        rated_ratings = [rating for rating in ratings if rating is not None]
        if not rated_ratings:
            return None
        return statistics.mean(rated_ratings)


@register_model('publisher')
class BookPublisher(ResourceBase):
    """Model for a publisher."""

    name: str
    imprint: str | None = None

    # Relations (real objects)
    book_objs: list[Book] = Field(default_factory=list, exclude=True)


class BookMedium(Enum):
    """Mediums for books."""

    UNSPECIFIED = 'unspecified'
    PRINT = 'print'
    EBOOK = 'ebook'
    AUDIOBOOK = 'audiobook'
    WEB = 'web'


class BookFormat(Enum):
    """Formats for books."""

    UNSPECIFIED = 'unspecified'

    HARDCOVER = 'hardcover'
    PAPERBACK = 'paperback'
    LUXE_EDITION = 'luxe-edition'
    POCKET = 'pocket'
    GRAPHICAL_NOVEL_ADAPTION = 'graphical-novel-adaption'
    EPUB = 'epub'
    EPUB_WATERMARK = 'epub-watermark'
    EPUB_DRM = 'epub-drm'
    PDF = 'pdf'
    PDF_WATERMARK = 'pdf-watermark'
    PDF_DRM = 'pdf-drm'
    WEBPAGE = 'webpage'


class BookLocationType(Enum):
    """Types of locations where a book can be accessed."""

    PHYSICAL = 'physical'
    EBOOK = 'ebook'
    AUDIOBOOK = 'audiobook'
    WEB = 'web'


@register_model('book_location')
class BookLocation(ResourceBase):
    """A location where an owned book can be accessed."""

    name: str
    location_type: BookLocationType
    address: str | None = None
    path: str | None = None
    url: AnyHttpUrl | None = None

    book_objs: list[Book] = Field(default_factory=list, exclude=True)

    @model_validator(mode='after')
    def validate_location_value(self) -> BookLocation:
        """Require the value field that matches this location's type."""
        expected_field = {
            BookLocationType.PHYSICAL: 'address',
            BookLocationType.EBOOK: 'path',
            BookLocationType.AUDIOBOOK: 'path',
            BookLocationType.WEB: 'url',
        }[self.location_type]
        for field in ('address', 'path', 'url'):
            value = getattr(self, field)
            if field == expected_field and not value:
                raise ValueError(
                    f'{field} is required for {self.location_type.value} '
                    'book locations.'
                )
            if field != expected_field and value is not None:
                raise ValueError(
                    f'{field} is not valid for '
                    f'{self.location_type.value} book locations.'
                )
        return self

    @property
    def location_label(self) -> str:
        """Get the label for the type-specific location value."""
        return {
            BookLocationType.PHYSICAL: 'Address',
            BookLocationType.EBOOK: 'Path',
            BookLocationType.AUDIOBOOK: 'Path',
            BookLocationType.WEB: 'URL',
        }[self.location_type]

    @property
    def location_value(self) -> str:
        """Get the type-specific location value."""
        value = getattr(
            self,
            {
                BookLocationType.PHYSICAL: 'address',
                BookLocationType.EBOOK: 'path',
                BookLocationType.AUDIOBOOK: 'path',
                BookLocationType.WEB: 'url',
            }[self.location_type],
        )
        return str(value) if value else ''

    @override
    def _get_details(self) -> list[str]:
        """Get the details for this object."""
        return [
            search_detail_for_enum('Type', self.location_type),
            search_detail(self.location_label, self.location_value),
            search_detail_for_obj_list('Books', 'title', self.book_objs),
        ]


class BookOwnerLoan(BaseModel):
    """A loan of a book by one owner to another owner."""

    loaned_to: str
    loaned_on: date | None = None
    due_date: date | None = None
    returned_on: date | None = None

    loaned_to_obj: Owner | None = Field(default=None, exclude=True)

    resolvable_fields: ClassVar[list[ResolvableField]] = [
        ResolvableField('loaned_to', 'loaned_to_obj', 'one-to-none')
    ]


class BookOwner(BaseModel):
    """Ownership details for a book and an owner."""

    owner: str
    location: str | None = None
    since: date | None = None
    note: str | None = None
    loans: list[BookOwnerLoan] = Field(default_factory=list)
    link: Link | None = None

    owner_obj: Owner | None = Field(default=None, exclude=True)
    location_obj: BookLocation | None = Field(default=None, exclude=True)

    resolvable_fields: ClassVar[list[ResolvableField]] = [
        ResolvableField('owner', 'owner_obj', 'one-to-many', 'book_objs'),
        ResolvableField(
            'location',
            'location_obj',
            'one-to-many',
            'book_objs',
        ),
    ]
    resolvable_children: ClassVar[tuple[str, ...]] = ('loans',)

    @model_validator(mode='before')
    @classmethod
    def migrate_legacy_loan_fields(cls, value: object) -> object:
        """Convert the former single-loan fields into a loan record."""
        if not isinstance(value, dict):
            return value

        normalized: dict[str, object] = {}
        for key in value:
            if not isinstance(key, str):
                return value
            normalized[key] = value[key]

        legacy_fields = ('loaned_to', 'loaned_on', 'due_date')
        if not any(field in normalized for field in legacy_fields):
            return value
        if 'loans' in normalized:
            raise ValueError(
                'Use either loans or the legacy single-loan fields, not both.'
            )

        legacy_loan = {
            field: normalized.pop(field)
            for field in legacy_fields
            if field in normalized
        }
        if legacy_loan.get('loaned_to') is not None:
            normalized['loans'] = [legacy_loan]
        else:
            normalized['loans'] = []

        return normalized

    @property
    def active_loans(self) -> list[BookOwnerLoan]:
        """Get the loans that have not yet been returned."""
        return [loan for loan in self.loans if loan.returned_on is None]


@register_model('book')
class Book(LabelledResource):
    """A book."""

    title: str
    isbn13: int | None = None
    publisher: str | None = None
    work_editions: list[str] = Field(default_factory=list)
    medium: BookMedium = BookMedium.UNSPECIFIED
    format: BookFormat = BookFormat.UNSPECIFIED
    owners: list[BookOwner] = Field(default_factory=list)

    @override
    @property
    def linting_findings(self) -> list[LintingFinding]:
        """Get linting findings for the model."""
        rv = super().linting_findings

        if len(self.work_edition_objs) == 0:
            rv.append(
                LintingFinding(
                    id='book-no-works-set',
                    resource_id=self.id,
                    error='No works set for this book',
                )
            )
        return rv

    @property
    def languages(self) -> list[str]:
        """Get the languages for this book."""
        rv: list[str] = []
        for edition in self.work_edition_objs:
            if edition.language:
                rv.append(edition.language)
        return list(set(rv))

    @field_validator('owners', mode='before')
    @classmethod
    def normalize_owners(cls, owners: object) -> object:
        """Accept legacy owner ID lists as well as detailed ownership data."""
        if owners is None:
            return []
        if not isinstance(owners, list):
            return owners

        return [
            {'owner': owner} if isinstance(owner, str) else owner
            for owner in owners
        ]

    @override
    def _get_details(self) -> list[str]:
        """Get the details for this object."""
        return [
            search_detail_for_obj_list(
                'Contributors', 'name', self.contributor_objs
            ),
            search_detail_for_obj('Publisher', 'name', self.publisher_obj),
            search_detail_for_obj('Imprint', 'imprint', self.publisher_obj),
            transformed_search_detail('ISBN', self.isbn13, _format_isbn),
            search_detail_for_enum('Medium', self.medium),
            search_detail_for_enum('Format', self.format),
            search_detail_for_obj_list(
                'Works', 'title', self.work_edition_objs
            ),
            search_detail_for_obj_list(
                'Collections', 'name', self.collection_objs
            ),
        ]

    @override
    def _get_search_terms(self) -> list[str]:
        """Get the search terms for this object."""
        return [str(self.isbn13)] if self.isbn13 is not None else []

    # Relationships (real objects)
    work_edition_objs: list[WorkEdition] = Field(
        default_factory=list, exclude=True
    )
    publisher_obj: BookPublisher = Field(default_factory=list, exclude=True)
    collection_objs: list[BookCollection] = Field(
        default_factory=list, exclude=True
    )
    reading_session_objs: list[ReadingSession] = Field(
        default_factory=list, exclude=True
    )

    resolvable_children: ClassVar[tuple[str, ...]] = ('owners',)

    resolvable_fields: ClassVar[list[ResolvableField]] = [
        ResolvableField('labels', 'label_objs', 'many-to-many', 'book_objs'),
        ResolvableField(
            'publisher', 'publisher_obj', 'one-to-many', 'book_objs'
        ),
        ResolvableField(
            'work_editions', 'work_edition_objs', 'many-to-many', 'book_objs'
        ),
    ]

    @property
    def contributor_objs(self) -> list[Contributor]:
        """Get a list of all contributors in this model."""
        all_contribs: list[Contributor] = []
        for work_edition in self.work_edition_objs:
            if work_edition.work_obj:
                all_contribs.extend(work_edition.work_obj.author_objs)
            all_contribs.extend(work_edition.illustrator_objs)
            all_contribs.extend(work_edition.translator_objs)

        rv: list[Contributor] = []
        for contributor in all_contribs:
            if contributor not in rv:
                rv.append(contributor)
        return rv

    # Properties
    @property
    def availability(self) -> ResourceAvailability:
        """Get the availability for this book."""
        return _aggregate_availability(self.availability_owner_objs)

    @property
    def availability_owner_objs(self) -> list[Owner]:
        """Get owners whose availability contributes to this book."""
        loan_recipients = (
            loan.loaned_to_obj
            for ownership in self.owners
            for loan in ownership.active_loans
            if loan.loaned_to_obj is not None
        )
        return [*self.owner_objs, *loan_recipients]

    @property
    def owner_objs(self) -> list[Owner]:
        """Get the resolved owners for this book."""
        return [
            owner.owner_obj
            for owner in self.owners
            if owner.owner_obj is not None
        ]

    def _get_unique_works(self) -> list[Work]:
        works_by_id: dict[str, Work] = {}
        for edition in self.work_edition_objs:
            if edition.work_obj is not None:
                works_by_id.setdefault(edition.work, edition.work_obj)

        return list(works_by_id.values())

    def _get_work_reading_state(self, work: Work) -> ReadingState:
        """Get state from the work and this book's abridged editions."""
        work_reading_state = work.reading_state
        editions = [
            edition
            for edition in self.work_edition_objs
            if edition.work_obj is work
        ]
        for reading_state in (
            ReadingState.FINISHED,
            ReadingState.READING,
            ReadingState.PAUSED,
            ReadingState.DID_NOT_FINISH,
        ):
            if work_reading_state == reading_state or any(
                edition.reading_state == reading_state for edition in editions
            ):
                return reading_state

        return ReadingState.NOT_READ

    def _get_works_with_specific_reading_state(
        self, reading_state: ReadingState
    ) -> list[Work]:
        return [
            work
            for work in self._get_unique_works()
            if self._get_work_reading_state(work) == reading_state
        ]

    @property
    def read_count(self) -> int:
        """Get the number of finished works in this book."""
        return len(
            self._get_works_with_specific_reading_state(ReadingState.FINISHED)
        )

    @property
    def reading_count(self) -> int:
        """Get the number of works being read in this book."""
        return len(
            self._get_works_with_specific_reading_state(ReadingState.READING)
        )

    @property
    def dnf_count(self) -> int:
        """Get the number of unfinished works in this book."""
        return len(
            self._get_works_with_specific_reading_state(
                ReadingState.DID_NOT_FINISH
            )
        )

    @property
    def paused_count(self) -> int:
        """Get the number of paused works in this book."""
        return len(
            self._get_works_with_specific_reading_state(ReadingState.PAUSED)
        )

    @property
    def not_read_count(self) -> int:
        """Get the number of unread works in this book."""
        return len(
            self._get_works_with_specific_reading_state(ReadingState.NOT_READ)
        )

    @property
    def read_percentage(self) -> float:
        """Get the percentage of works for this book that are finished."""
        works = self._get_unique_works()
        if not works:
            return 0.0

        return self.read_count / len(works) * 100

    @property
    def rating(self) -> float | None:
        """Get the average rating for this book."""
        ratings = [
            rs_obj.book_rating.rating
            for rs_obj in self.reading_session_objs
            if rs_obj.book_rating
        ]
        if not ratings:
            return None
        return statistics.mean(ratings)

    # Data retrievals
    def is_owned_by_owner(self, owner: Owner | None) -> bool:
        """Check if this book is owned by a specific owner."""
        return owner in self.owner_objs


class ReadingState(Enum):
    """The state of a reading session."""

    NOT_READ = 'not-read'
    READING = 'reading'
    PAUSED = 'paused'
    FINISHED = 'finished'
    DID_NOT_FINISH = 'did-not-finish'


class Rating(BaseModel):
    """A object for a rating."""

    rating: float
    note: str | None = None


@register_model('reading_session')
class ReadingSession(LabelledResource):
    """A reading session."""

    work_edition: str
    book: str
    state: ReadingState

    startdate: date | None = None
    enddate: date | None = None
    work_rating: Rating | None = None
    book_rating: Rating | None = None

    # Relationships (real objects)
    work_edition_obj: WorkEdition | None = Field(default=None, exclude=True)
    book_obj: Book | None = Field(default=None, exclude=True)

    resolvable_fields: ClassVar[list[ResolvableField]] = [
        ResolvableField(
            'labels', 'label_objs', 'many-to-many', 'reading_sessions_objs'
        ),
        ResolvableField(
            'work_edition',
            'work_edition_obj',
            'one-to-many',
            'reading_session_objs',
        ),
        ResolvableField(
            'book', 'book_obj', 'one-to-many', 'reading_session_objs'
        ),
    ]

    @override
    @property
    def linting_findings(self) -> list[LintingFinding]:
        """Get linting findings for the model."""
        rv = super().linting_findings

        if all(
            [
                self.state != ReadingState.FINISHED,
                self.state != ReadingState.DID_NOT_FINISH,
                self.enddate is not None,
            ]
        ):
            rv.append(
                LintingFinding(
                    id='reading-session-enddate-set',
                    resource_id=self.id,
                    error='Enddate set but work not '
                    '"Finished" or "Did not finish".',
                )
            )

        if self.startdate and self.enddate and self.startdate > self.enddate:
            rv.append(
                LintingFinding(
                    id='reading-session-enddate-smaller-then-startdate',
                    resource_id=self.id,
                    error='Startdate is after enddate',
                )
            )

        return rv

    @override
    def _get_resource_type(self) -> str:
        """Get the resource type for this object."""
        return 'Reading session'

    @override
    def _get_title(self) -> str:
        """Get a display title for this reading session."""
        if self.work_edition_obj:
            return self.work_edition_obj.title
        if self.book_obj:
            return self.book_obj.title
        return self.id or 'Reading session'

    @override
    def _get_details(self) -> list[str]:
        """Get the details for this object."""
        return [
            search_detail_for_obj(
                'Work edition', 'title', self.work_edition_obj
            ),
            search_detail_for_obj('Book', 'title', self.book_obj),
            search_detail_for_enum('State', self.state),
            search_detail(
                'Start date',
                str(self.startdate) if self.startdate else None,
            ),
            search_detail(
                'End date', str(self.enddate) if self.enddate else None
            ),
            search_detail(
                'Work rating',
                str(self.work_rating.rating) if self.work_rating else None,
            ),
            search_detail(
                'Work rating note',
                self.work_rating.note if self.work_rating else None,
            ),
            search_detail(
                'Book rating',
                str(self.book_rating.rating) if self.book_rating else None,
            ),
            search_detail(
                'Book rating note',
                self.book_rating.note if self.book_rating else None,
            ),
        ]

    @property
    def effective_enddate(self) -> date | None:
        """Get the end date, using today for an active reading session."""
        if self.enddate is not None:
            return self.enddate
        if self.state is ReadingState.READING:
            return date.today()
        return None

    @property
    def duration(self) -> timedelta | None:
        """Get the elapsed time between the start and effective end dates."""
        if self.startdate is None or self.effective_enddate is None:
            return None

        return self.effective_enddate - self.startdate

    @property
    def rating(self) -> float | None:
        """Get the average rating for this Reading Session."""
        ratings: list[float] = []
        if self.work_rating:
            ratings.append(self.work_rating.rating)
        if self.book_rating:
            ratings.append(self.book_rating.rating)
        return None if len(ratings) == 0 else statistics.mean(ratings)


@register_model('label')
class Label(ResourceBase):
    """A label."""

    name: str
    color: str | None = Field(
        default=None,
        pattern=r'^#(?:[0-9A-Fa-f]{3}|[0-9A-Fa-f]{4}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})$',
    )

    # Relationships (real objects)
    contributor_objs: list[Contributor] = Field(
        default_factory=list, exclude=True
    )
    work_objs: list[Work] = Field(default_factory=list, exclude=True)
    work_edition_objs: list[WorkEdition] = Field(
        default_factory=list, exclude=True
    )
    series_objs: list[Series] = Field(default_factory=list, exclude=True)
    reading_list_objs: list[ReadingList] = Field(
        default_factory=list, exclude=True
    )
    reading_session_objs: list[ReadingSession] = Field(
        default_factory=list, exclude=True
    )
    book_objs: list[Book] = Field(default_factory=list, exclude=True)
    owner_objs: list[Owner] = Field(default_factory=list, exclude=True)
    book_collection_objs: list[BookCollection] = Field(
        default_factory=list, exclude=True
    )

    @property
    def resource_count(self) -> int:
        """Retrieve the total number of resources."""
        return (
            len(self.contributor_objs)
            + len(self.work_objs)
            + len(self.work_edition_objs)
            + len(self.series_objs)
            + len(self.reading_list_objs)
            + len(self.reading_session_objs)
            + len(self.book_objs)
            + len(self.owner_objs)
            + len(self.book_collection_objs)
        )


class ReadingListItem(BaseModel):
    """A item in a reading list."""

    order: int | None = None
    work: str | None = None
    work_edition: str | None = None
    note: str | None = None

    # Relationships (real objects)
    work_obj: Work | None = Field(default=None, exclude=True)
    work_edition_obj: WorkEdition | None = Field(default=None, exclude=True)

    # Resolve definitions
    resolvable_fields: ClassVar[list[ResolvableField]] = [
        ResolvableField('work', 'work_obj', 'one-to-none'),
        ResolvableField('work_edition', 'work_edition_obj', 'one-to-none'),
    ]

    @model_validator(mode='after')
    def require_work_or_edition(self) -> ReadingListItem:
        """Require a work or an edition to identify the reading-list item."""
        if not self.work and not self.work_edition:
            raise ValueError('Either work or work_edition must be set')
        return self

    def after_resolve(self) -> None:
        """Derive the work relationship when only an edition was specified."""
        if self.work is None and self.work_edition_obj is not None:
            self.work = self.work_edition_obj.work
            self.work_obj = self.work_edition_obj.work_obj


@register_model('reading_list')
class ReadingList(LabelledResource):
    """A list of resources."""

    name: str
    works: list[ReadingListItem] = Field(default_factory=list)
    inherit: list[str] = Field(default_factory=list)
    inherit_objs: list[ReadingList] = Field(default_factory=list, exclude=True)
    prune_read_items: bool = False

    resolvable_children: ClassVar[tuple[str, ...]] = ('works',)

    resolvable_fields: ClassVar[list[ResolvableField]] = [
        ResolvableField(
            'labels', 'label_objs', 'many-to-many', 'reading_list_objs'
        ),
        ResolvableField('inherit', 'inherit_objs', 'many-to-none'),
    ]

    @model_validator(mode='after')
    def assign_missing_work_orders(self) -> ReadingList:
        """Assign unspecified work orders after the list's explicit orders."""
        next_order = (
            max(
                (item.order for item in self.works if item.order is not None),
                default=0,
            )
            + 1
        )
        for item in self.works:
            if item.order is None:
                item.order = next_order
                next_order += 1
        return self

    @property
    def combined_works(self) -> list[ReadingListItem]:
        """Get this list's works, applying configured read-item pruning."""
        return _get_combined_works(self, set())

    @override
    @property
    def linting_findings(self) -> list[LintingFinding]:
        """Get linting findings for the model."""
        rv = super().linting_findings

        orders = [work.order for work in self.combined_works]
        double = set([order for order in orders if orders.count(order) > 1])

        for double_order in double:
            rv.append(
                LintingFinding(
                    id='reading-list-double-order',
                    resource_id=self.id,
                    error=f'Order {double_order} is double in the list.',
                )
            )

        all_works = [
            work.work_obj.id or ''
            for work in self.combined_works
            if work.work_obj is not None
        ]
        double_works: set[str] = set(
            [work for work in all_works if all_works.count(work) > 1]
        )

        for double_work in double_works:
            rv.append(
                LintingFinding(
                    id='reading-list-double-work',
                    resource_id=self.id,
                    error=f'Work "{double_work}" is double in the list.',
                )
            )

        if _has_inheritance_cycle(self, frozenset()):
            rv.append(
                LintingFinding(
                    id='reading-list-inheritance-cycle',
                    resource_id=self.id,
                    error='This reading list has a circular inheritance.',
                )
            )

        return rv

    @override
    def _get_resource_type(self) -> str:
        """Get the resource type for this object."""
        return 'Reading list'

    @override
    def _get_details(self) -> list[str]:
        """Get the details for this object."""
        works = [
            item.work_obj
            for item in self.combined_works
            if item.work_obj is not None
        ]
        return [search_detail_for_obj_list('Works', 'title', works)]

    def _get_works_with_specific_reading_state(
        self, reading_state: ReadingState
    ) -> list[Work]:
        return [
            work.work_obj
            for work in self.combined_works
            if work.work_obj is not None
            and work.work_obj.reading_state == reading_state
        ]

    # Properties
    @property
    def read_count(self) -> int:
        """Get the number of works that are read in this list."""
        return len(
            self._get_works_with_specific_reading_state(ReadingState.FINISHED)
        )

    @property
    def reading_count(self) -> int:
        """Get the number of works that are being read in this list."""
        return len(
            self._get_works_with_specific_reading_state(ReadingState.READING)
        )

    @property
    def dnf_count(self) -> int:
        """Get the number of works that are are not finished in this list."""
        return len(
            self._get_works_with_specific_reading_state(
                ReadingState.DID_NOT_FINISH
            )
        )

    @property
    def paused_count(self) -> int:
        """Get the number of works that are are paused in this list."""
        return len(
            self._get_works_with_specific_reading_state(ReadingState.PAUSED)
        )

    @property
    def not_read_count(self) -> int:
        """Get the number of works that are are not read in this list."""
        return len(
            self._get_works_with_specific_reading_state(ReadingState.NOT_READ)
        )

    @property
    def read_percentage(self) -> float:
        """Get the percentage of works in this list that are finished."""
        if not self.combined_works:
            return 0.0

        return self.read_count / len(self.combined_works) * 100

    @property
    def rating(self) -> float | None:
        """Get the average rating for this work."""
        ratings = [
            rs_obj.work_obj.rating
            for rs_obj in self.combined_works
            if rs_obj.work_obj
        ]
        rated_ratings = [rating for rating in ratings if rating is not None]
        if not rated_ratings:
            return None
        return statistics.mean(rated_ratings)


def _get_combined_works(
    reading_list: ReadingList, ancestors: set[int]
) -> list[ReadingListItem]:
    if id(reading_list) in ancestors:
        return []

    next_ancestors = ancestors | {id(reading_list)}
    combined = list(reading_list.works)
    max_order = max(
        (item.order for item in combined if item.order is not None),
        default=0,
    )
    for inherited_list in reading_list.inherit_objs:
        inherited_works = _get_combined_works(inherited_list, next_ancestors)
        for item in inherited_works:
            item_order = item.order if item.order is not None else 0
            combined.append(
                item.model_copy(update={'order': max_order + item_order})
            )
        if inherited_works:
            max_order = max(
                item.order for item in combined if item.order is not None
            )
    if reading_list.prune_read_items:
        combined = [
            item
            for item in combined
            if item.work_obj is None
            or item.work_obj.reading_state
            not in (ReadingState.FINISHED, ReadingState.DID_NOT_FINISH)
        ]
    return combined


def _has_inheritance_cycle(
    reading_list: ReadingList, ancestors: frozenset[int]
) -> bool:
    if id(reading_list) in ancestors:
        return True
    next_ancestors = ancestors | {id(reading_list)}
    return any(
        _has_inheritance_cycle(inherited_list, next_ancestors)
        for inherited_list in reading_list.inherit_objs
    )


class OwnerType(Enum):
    """Type for a owner."""

    UNSPECIFIED = 'unspecified'
    PERSON = 'person'
    LIBRARY = 'library'
    STORE = 'store'


class Availability(Enum):
    """Availability for a owner."""

    NOT_AVAILABLE = 'not-available'
    DIRECTLY_AVAILABLE = 'directly'
    INDIRECTLY_AVAILABLE = 'indirectly'


@register_model('owner')
class Owner(LabelledResource):
    """Model for a owner."""

    name: str
    owner_type: OwnerType = OwnerType.UNSPECIFIED
    availability: Availability = Availability.NOT_AVAILABLE

    # Relationships (real objects)
    book_objs: list[Book] = Field(default_factory=list, exclude=True)

    resolvable_fields: ClassVar[list[ResolvableField]] = [
        ResolvableField('labels', 'label_objs', 'many-to-many', 'owner_objs')
    ]

    @override
    @property
    def linting_findings(self) -> list[LintingFinding]:
        """Get linting findings for the model."""
        rv = super().linting_findings
        if (
            self.owner_type in (OwnerType.STORE, OwnerType.LIBRARY)
            and self.availability == Availability.INDIRECTLY_AVAILABLE
        ):
            rv.append(
                LintingFinding(
                    id='owner-store-library-indirect',
                    resource_id=self.id,
                    error='A "store" or "library" should never '
                    'be "indirectly" available.',
                )
            )
        return rv

    @override
    def _get_details(self) -> list[str]:
        """Get the details for this object."""
        return [
            search_detail_for_enum('Type', self.owner_type),
            search_detail_for_enum('Availability', self.availability),
            search_detail_for_obj_list('Books', 'title', self.book_objs),
        ]


class SeriesItem(BaseModel):
    """A item in a serie."""

    number: int
    work: str

    # Relationships (real objects)
    work_obj: Work | None = Field(default=None, exclude=True)
    series_obj: Series | None = Field(default=None, exclude=True)

    # Resolve definitions
    resolvable_fields: ClassVar[list[ResolvableField]] = [
        ResolvableField('work', 'work_obj', 'one-to-many', 'series_objs'),
    ]


@register_model('series')
class Series(LabelledResource):
    """A serie of works."""

    name: str
    works: list[SeriesItem] = Field(default_factory=list)

    resolvable_children: ClassVar[tuple[str, ...]] = ('works',)

    resolvable_fields: ClassVar[list[ResolvableField]] = [
        ResolvableField('labels', 'label_objs', 'many-to-many', 'series_objs')
    ]

    @override
    @property
    def linting_findings(self) -> list[LintingFinding]:
        """Get linting findings for the model."""
        rv = super().linting_findings

        orders = [work.number for work in self.works]
        double = set([order for order in orders if orders.count(order) > 1])

        for double_order in double:
            rv.append(
                LintingFinding(
                    id='series-double-number',
                    resource_id=self.id,
                    error=f'Number {double_order} is double in the series.',
                )
            )

        all_works = [
            work.work_obj.id or ''
            for work in self.works
            if work.work_obj is not None
        ]
        double_works: set[str] = set(
            [work for work in all_works if all_works.count(work) > 1]
        )

        for double_work in double_works:
            rv.append(
                LintingFinding(
                    id='series-double-work',
                    resource_id=self.id,
                    error=f'Work "{double_work}" is double in the series.',
                )
            )

        return rv

    @override
    def _get_details(self) -> list[str]:
        """Get the details for this object."""
        works = [
            item.work_obj for item in self.works if item.work_obj is not None
        ]
        return [search_detail_for_obj_list('Works', 'title', works)]

    def _get_works_with_specific_reading_state(
        self, reading_state: ReadingState
    ) -> list[Work]:
        return [
            item.work_obj
            for item in self.works
            if item.work_obj is not None
            and item.work_obj.reading_state == reading_state
        ]

    @property
    def read_count(self) -> int:
        """Get the number of finished works in this series."""
        return len(
            self._get_works_with_specific_reading_state(ReadingState.FINISHED)
        )

    @property
    def reading_count(self) -> int:
        """Get the number of works being read in this series."""
        return len(
            self._get_works_with_specific_reading_state(ReadingState.READING)
        )

    @property
    def dnf_count(self) -> int:
        """Get the number of unfinished works in this series."""
        return len(
            self._get_works_with_specific_reading_state(
                ReadingState.DID_NOT_FINISH
            )
        )

    @property
    def paused_count(self) -> int:
        """Get the number of paused works in this series."""
        return len(
            self._get_works_with_specific_reading_state(ReadingState.PAUSED)
        )

    @property
    def not_read_count(self) -> int:
        """Get the number of unread works in this series."""
        return len(
            self._get_works_with_specific_reading_state(ReadingState.NOT_READ)
        )

    @property
    def read_percentage(self) -> float:
        """Get the percentage of works in this series that are finished."""
        if not self.works:
            return 0.0

        return self.read_count / len(self.works) * 100

    @property
    def rating(self) -> float | None:
        """Get the average rating for this work."""
        ratings = [
            rs_obj.work_obj.rating for rs_obj in self.works if rs_obj.work_obj
        ]
        rated_ratings = [rating for rating in ratings if rating is not None]
        if not rated_ratings:
            return None
        return statistics.mean(rated_ratings)


class ResourceSpec[T: ResourceBase](ResourceBase, ABC):
    """Generic specification."""

    @abstractmethod
    def is_satisfied_by(self, obj: T) -> bool:
        """Determines if the specification is valid."""


class CompountResourceSpec[T: ResourceBase](ResourceSpec[T]):
    """Spec for more then one spec."""

    specs: list[str]

    # Relationships (real objects)
    spec_objs: list[ResourceSpec[T]] = Field(default_factory=list, exclude=True)

    resolvable_fields: ClassVar[list[ResolvableField]] = [
        ResolvableField('specs', 'spec_objs', 'many-to-none')
    ]


class AnyResourceSpec[T: ResourceBase](CompountResourceSpec[T]):
    """Satisifies when any spec is satisfied."""

    @override
    def is_satisfied_by(self, obj: T) -> bool:
        """Return True when any of the given specs is true."""
        return any([spec.is_satisfied_by(obj) for spec in self.spec_objs])


class AllResourceSpec[T: ResourceBase](CompountResourceSpec[T]):
    """Satisifies when all specs are satisfied."""

    @override
    def is_satisfied_by(self, obj: T) -> bool:
        """Return True when any of the given specs is true."""
        return all([spec.is_satisfied_by(obj) for spec in self.spec_objs])


ReadingSessionSpec = ResourceSpec[ReadingSession]

register_model('reading_session_any_spec')(AnyResourceSpec[ReadingSession])
register_model('reading_session_all_spec')(AllResourceSpec[ReadingSession])


@register_model('reading_session_is_finished')
class IsFinishedReadingSessionSpec(ReadingSessionSpec):
    """Determines if a ReadingSession is finished."""

    @override
    def is_satisfied_by(self, obj: ReadingSession) -> bool:
        """Check if the book is finished."""
        return obj.state == ReadingState.FINISHED


@register_model('reading_session_started_after')
class StartedAfterReadingSessionSpec(ReadingSessionSpec):
    """Determines if a ReadingSession is start after a specific date."""

    date: date

    @override
    def is_satisfied_by(self, obj: ReadingSession) -> bool:
        """Check if the book is finished."""
        if not obj.startdate:
            return False
        return obj.startdate >= self.date


@register_model('reading_session_started_before')
class StartedBeforeReadingSessionSpec(ReadingSessionSpec):
    """Determines if a ReadingSession is start after a specific date."""

    date: date

    @override
    def is_satisfied_by(self, obj: ReadingSession) -> bool:
        """Check if the book is finished."""
        if not obj.startdate:
            return False
        return obj.startdate <= self.date


@register_model('reading_session_finished_after')
class FinishedAfterReadingSessionSpec(ReadingSessionSpec):
    """Determines if a ReadingSession is finished after a specific date."""

    date: date

    @override
    def is_satisfied_by(self, obj: ReadingSession) -> bool:
        """Check if the book is finished."""
        if not obj.enddate:
            return False
        return obj.enddate >= self.date


@register_model('reading_session_finished_before')
class FinishedBeforeReadingSessionSpec(ReadingSessionSpec):
    """Determines if a ReadingSession is finished before a specific date."""

    date: date

    @override
    def is_satisfied_by(self, obj: ReadingSession) -> bool:
        """Check if the book is finished."""
        if not obj.enddate:
            return False
        return obj.enddate <= self.date


@register_model('reading_session_edition_language')
class SpecificLanguageReadingSessionSpec(ReadingSessionSpec):
    """Determines if a ReadingSession has a edition of a specific language."""

    language: str

    @override
    def is_satisfied_by(self, obj: ReadingSession) -> bool:
        """Check if the work edition has the correct language."""
        if not obj.work_edition_obj:
            return False
        return obj.work_edition_obj.language == self.language


@register_model('reading_session_no_start_date')
class NoStartDateReadingSessionSpec(ReadingSessionSpec):
    """Check if the work edition has no startdate."""

    @override
    def is_satisfied_by(self, obj: ReadingSession) -> bool:
        """Check if the work edition has the correct language."""
        return obj.startdate is None


@register_model('reading_session_no_end_date')
class NoEndDateReadingSessionSpec(ReadingSessionSpec):
    """Determines if a ReadingSession has a no enddate."""

    @override
    def is_satisfied_by(self, obj: ReadingSession) -> bool:
        """Check if the work edition has no enddate."""
        return obj.enddate is None


@register_model('reading_session_edition_type')
class SpecificTypeReadingSessionSpec(ReadingSessionSpec):
    """Determines if a ReadingSession has a edition of a specific type."""

    edition_type: WorkEditionType

    @override
    def is_satisfied_by(self, obj: ReadingSession) -> bool:
        """Check if the work edition has the correct type."""
        if not obj.work_edition_obj:
            return False
        return obj.work_edition_obj.edition_type == self.edition_type


@register_model('reading_session_work_category')
class SpecificWorkCategoryReadingSessionSpec(ReadingSessionSpec):
    """Determines if a ReadingSession has a work of a specific category."""

    category: WorkType

    @override
    def is_satisfied_by(self, obj: ReadingSession) -> bool:
        """Check if the work has the correct type."""
        if not obj.work_edition_obj:
            return False
        if not obj.work_edition_obj.work_obj:
            return False
        return obj.work_edition_obj.work_obj.work_type == self.category


class ReadingChallengeState(Enum):
    """Reading challenge states."""

    IN_PROGRESS = 'in_progress'
    CLOSED = 'closed'


class ReadingChallengeResult(Enum):
    """Reading challenge results."""

    REACHED = 1
    NOT_REACHED = 2
    IN_PROGRESS = 3


@register_model('reading_challenge')
class ReadingChallenge(ResourceBase):
    """Model for a reading challenge."""

    name: str
    spec: str
    goal: int
    state: ReadingChallengeState
    only_unique_works: bool = True

    # Relationships (real objects)
    spec_obj: ReadingSessionSpec | None = Field(default=None, exclude=True)

    resolvable_fields: ClassVar[list[ResolvableField]] = [
        ResolvableField('spec', 'spec_obj', 'one-to-none')
    ]

    def get_estimate_finish_time(
        self, reading_sessions: dict[str, ReadingSession]
    ) -> date | None:
        """Get the estimated finish time for the challenge.

        Uses the startdate of the first session in the challenge and the enddate
        of the last session. It then calculates how many days there are in
        between and uses that to calculate the average days of reading time per
        work. It uses that to calculate how long it would take to get to the
        goal.

        For a reached challenge, return the end date of the goal-th finished
        session. For an in-progress challenge, estimate the finish date from
        its dated finished sessions. Return None when there is not enough date
        information or when a closed challenge has not been reached.
        """
        result = self.get_result(reading_sessions)
        sessions = self.get_sessions(reading_sessions)
        if result == ReadingChallengeResult.REACHED:
            finish_dates = sorted(
                session.enddate
                for session in sessions.values()
                if session.state == ReadingState.FINISHED
                and session.enddate is not None
            )
            if self.goal <= 0 or len(finish_dates) < self.goal:
                return None
            return finish_dates[self.goal - 1]

        if self.state == ReadingChallengeState.CLOSED:
            return None

        dates = [
            (session.startdate, session.enddate)
            for session in sessions.values()
            if session.startdate
            and session.enddate
            and session.state == ReadingState.FINISHED
        ]
        if len(dates) < 2:
            return None

        first_date = min([session_date[0] for session_date in dates])
        last_date = max([session_date[1] for session_date in dates])
        diff = last_date - first_date
        avg_per_session = diff / len(dates)

        return last_date + (avg_per_session * (self.goal - len(sessions)))

    def get_sessions(
        self, reading_sessions: dict[str, ReadingSession]
    ) -> dict[str, ReadingSession]:
        """Get the sessions in this reading challenge."""
        if not self.spec_obj:
            return {}
        seen_works: list[str] = []
        rv: dict[str, ReadingSession] = {}
        for obj_id, obj in reading_sessions.items():
            if (
                not self.spec_obj.is_satisfied_by(obj)
                or obj.work_edition_obj is None
            ):
                continue

            if not (
                self.only_unique_works
                and obj.work_edition_obj.work in seen_works
            ):
                seen_works.append(obj.work_edition_obj.work)
                rv[obj_id] = obj

        return rv

    def get_count(self, reading_sessions: dict[str, ReadingSession]) -> int:
        """Get the number of reading sessions inside this challenge."""
        if not self.spec_obj:
            return 0

        return len(self.get_sessions(reading_sessions))

    def get_result(
        self, reading_sessions: dict[str, ReadingSession]
    ) -> ReadingChallengeResult:
        """Retrieve the result of a reading challenge."""
        reached = self.get_count(reading_sessions) >= self.goal

        if self.state == ReadingChallengeState.IN_PROGRESS and not reached:
            return ReadingChallengeResult.IN_PROGRESS

        if self.state == ReadingChallengeState.CLOSED and not reached:
            return ReadingChallengeResult.NOT_REACHED

        return ReadingChallengeResult.REACHED
