"""Tests for the Relac Model."""

from datetime import date

import pytest
from pydantic import ValidationError

from relac.exceptions import DoubleModelNameError
from relac.model import (
    Book,
    ChapterAnalysis,
    Character,
    IsFinishedReadingSessionSpec,
    Label,
    Location,
    ReadingChallenge,
    ReadingChallengeState,
    ReadingList,
    ReadingListItem,
    ReadingSession,
    ReadingState,
    ResourceBase,
    StartedAfterReadingSessionSpec,
    Work,
    WorkEdition,
    WorkEditionType,
    register_model,
)


def test_chapter_analysis_rejects_reversed_range() -> None:
    """A chapter range must end at or after its first chapter."""
    with pytest.raises(ValidationError, match='end_number'):
        ChapterAnalysis(number=17, end_number=1)


def test_work_part_titles_resolve_from_part_numbers() -> None:
    """Keep the numeric part identifier while providing a display title."""
    work = Work(
        title='Test Work',
        authors=[],
        parts=[{'number': 1, 'title': 'The Beginning'}],
    )

    assert work.get_part_title(1) == 'The Beginning'
    assert work.get_part_label(1) == 'The Beginning'
    assert work.get_part_label(2) == 'Part 2'


def test_legacy_narrator_notes_migrate_to_work_character_note() -> None:
    """Keep reading narrator notes from existing work YAML."""
    work = Work.model_validate(
        {
            'title': 'Test Work',
            'authors': [],
            'narrator': {
                'perspective': 'first-person',
                'notes': 'The narrator note.',
            },
        },
        extra='forbid',
    )

    assert work.character_note == 'The narrator note.'
    assert work.narrator is not None


def test_conflicting_legacy_and_work_character_notes_are_rejected() -> None:
    """Reject differing note values instead of discarding either one."""
    with pytest.raises(ValidationError, match='Conflicting values'):
        Work.model_validate(
            {
                'title': 'Test Work',
                'authors': [],
                'character_note': 'The work character note.',
                'narrator': {
                    'perspective': 'first-person',
                    'notes': 'The legacy narrator note.',
                },
            },
            extra='forbid',
        )


def test_character_nicknames_default_to_empty_list() -> None:
    """Characters without nicknames have an empty nickname list."""
    character = Character(id='character.test', first_name='Test')

    assert character.nicknames == []
    assert character.titles == []


@pytest.mark.parametrize(
    ('data', 'full_name', 'formal_name'),
    [
        ({'first_name': 'Plato'}, 'Plato', 'Plato'),
        (
            {
                'first_name': 'Jan',
                'middle_names': ' Willem ',
                'surname_prefix': 'van der',
                'last_name': 'Berg',
            },
            'Jan Willem van der Berg',
            'van der Berg',
        ),
        (
            {
                'first_name': 'Tony',
                'middle_names': 'Edward',
                'last_name': 'Stark',
                'titles': ['Dr.'],
            },
            'Dr. Tony Edward Stark',
            'Dr. Stark',
        ),
        (
            {
                'first_name': 'Anna',
                'patronymic': 'Ivanovna',
                'last_name': 'Smirnova',
                'titles': ['Dr.'],
            },
            'Dr. Anna Ivanovna Smirnova',
            'Anna Ivanovna',
        ),
        (
            {'first_name': '  A  ', 'middle_names': ' ', 'last_name': ' B '},
            'A B',
            'B',
        ),
    ],
)
def test_character_names(data: dict, full_name: str, formal_name: str) -> None:
    """Format and serialize structured character names."""
    character = Character.model_validate(data)
    assert character.full_name == full_name
    assert character.formal_name == formal_name
    assert character.model_dump()['full_name'] == full_name
    assert character.model_dump()['formal_name'] == formal_name


def test_character_legacy_name() -> None:
    """Accept legacy names while rejecting ambiguous or missing names."""
    character = Character.model_validate(
        {'name': 'Edith Elaine Bostwick'}, extra='forbid'
    )
    assert character.first_name == 'Edith'
    assert character.last_name == 'Elaine Bostwick'
    assert character.full_name == 'Edith Elaine Bostwick'
    assert Character.model_validate({'name': 'Plato'}).last_name is None
    with pytest.raises(ValidationError):
        Character.model_validate({}, extra='forbid')
    with pytest.raises(ValidationError):
        Character.model_validate(
            {'name': 'Old Name', 'first_name': 'New'}, extra='forbid'
        )


def test_location_coordinates_are_optional_and_bounded() -> None:
    """Accept valid coordinates, including zero, and bound their ranges."""
    location = Location(
        name='Origin',
        latitude=0,
        longitude=0,
    )

    assert location.latitude == 0
    assert location.longitude == 0

    with pytest.raises(ValidationError):
        Location(name='Invalid latitude', latitude=91, longitude=0)
    with pytest.raises(ValidationError):
        Location(name='Invalid longitude', latitude=0, longitude=-181)


@pytest.mark.parametrize(
    'color',
    ['#abc', '#abcd', '#aabbcc', '#aabbccdd'],
)
def test_label_accepts_css_hex_colors(color: str) -> None:
    """Labels can use CSS hex colors, and omit them by default."""
    assert Label(name='Reading').color is None
    assert Label(name='Reading', color=color).color == color


@pytest.mark.parametrize('color', ['red', 'aabbcc', '#12xz56', '#12345'])
def test_label_rejects_non_hex_colors(color: str) -> None:
    """Labels reject colors that are not CSS hex color codes."""
    with pytest.raises(ValidationError):
        Label(name='Reading', color=color)


@pytest.mark.parametrize(
    ('latitude', 'longitude'),
    [(1, None), (None, 1)],
)
def test_location_coordinates_must_be_a_pair(
    latitude: float | None,
    longitude: float | None,
) -> None:
    """Require both coordinate values or neither."""
    with pytest.raises(ValidationError, match='specified together'):
        Location(
            name='Incomplete coordinates',
            latitude=latitude,
            longitude=longitude,
        )


def test_work_edition_type_uses_abridged_spelling() -> None:
    """Use the corrected value while accepting the previous spelling."""
    assert WorkEditionType.ABRIDGED.value == 'abridged'
    assert WorkEditionType.ABRIGED is WorkEditionType.ABRIDGED
    assert WorkEditionType('abriged') is WorkEditionType.ABRIDGED


def test_book_counts_read_abridged_work_edition() -> None:
    """An abridged edition counts as read for its containing book."""
    work = Work(id='work.test', title='Test Work', authors=[])
    edition = WorkEdition(
        id='work_edition.test',
        title='Abridged Edition',
        work='work.test',
        edition_type=WorkEditionType.ABRIDGED,
        work_obj=work,
        reading_session_objs=[
            ReadingSession(
                work_edition='work_edition.test',
                book='book.test',
                state=ReadingState.FINISHED,
            )
        ],
    )
    work.edition_objs.append(edition)
    book = Book(
        id='book.test',
        title='Test Book',
        work_edition_objs=[edition],
    )

    assert work.reading_state == ReadingState.NOT_READ
    assert book.read_count == 1
    assert book.read_percentage == 100


def test_book_does_not_count_abridged_edition_in_another_book() -> None:
    """Abridged reading only counts for a book containing that edition."""
    work = Work(id='work.test', title='Test Work', authors=[])
    read_edition = WorkEdition(
        id='work_edition.read',
        title='Abridged Edition',
        work='work.test',
        edition_type=WorkEditionType.ABRIDGED,
        work_obj=work,
        reading_session_objs=[
            ReadingSession(
                work_edition='work_edition.read',
                book='book.read',
                state=ReadingState.FINISHED,
            )
        ],
    )
    unread_edition = WorkEdition(
        id='work_edition.unread',
        title='Unread Edition',
        work='work.test',
        work_obj=work,
    )
    work.edition_objs.extend([read_edition, unread_edition])
    book = Book(
        id='book.unread',
        title='Unread Book',
        work_edition_objs=[unread_edition],
    )

    assert work.reading_state == ReadingState.NOT_READ
    assert book.read_count == 0
    assert book.not_read_count == 1


def test_reading_list_combines_inherited_work_orders() -> None:
    """Append inherited lists after local and preceding inherited works."""
    first_inherited = ReadingList(
        id='reading_list.first',
        name='First inherited list',
        works=[
            ReadingListItem(order=1, work='work.first'),
            ReadingListItem(order=2, work='work.second'),
        ],
    )
    second_inherited = ReadingList(
        id='reading_list.second',
        name='Second inherited list',
        works=[ReadingListItem(order=1, work='work.third')],
    )
    reading_list = ReadingList(
        id='reading_list.combined',
        name='Combined list',
        works=[
            ReadingListItem(order=3, work='work.local'),
            ReadingListItem(work='work.local_without_order'),
        ],
        inherit_objs=[first_inherited, second_inherited],
    )

    assert [item.order for item in reading_list.works] == [3, 4]
    assert [item.work for item in reading_list.combined_works] == [
        'work.local',
        'work.local_without_order',
        'work.first',
        'work.second',
        'work.third',
    ]
    assert [item.order for item in reading_list.combined_works] == [
        3,
        4,
        5,
        6,
        7,
    ]


def test_reading_list_item_requires_work_or_work_edition() -> None:
    """Require one of the two supported ways to identify the work."""
    with pytest.raises(ValidationError, match='Either work or work_edition'):
        ReadingListItem()

    assert ReadingListItem(work='work.test').work == 'work.test'
    assert (
        ReadingListItem(work_edition='work_edition.test').work_edition
        == 'work_edition.test'
    )


def test_reading_list_prunes_finished_and_did_not_finish_items() -> None:
    """Prune finished and did-not-finish works from the combined list."""

    def work_with_state(work_id: str, state: ReadingState | None) -> Work:
        work = Work(id=work_id, title=work_id, authors=[])
        if state is not None:
            edition_id = f'{work_id}.edition'
            edition = WorkEdition(
                id=edition_id,
                title=edition_id,
                work=work_id,
                work_obj=work,
                reading_session_objs=[
                    ReadingSession(
                        work_edition=edition_id,
                        book='book.test',
                        state=state,
                    )
                ],
            )
            work.edition_objs.append(edition)
        return work

    finished = work_with_state('work.finished', ReadingState.FINISHED)
    did_not_finish = work_with_state(
        'work.did_not_finish', ReadingState.DID_NOT_FINISH
    )
    paused = work_with_state('work.paused', ReadingState.PAUSED)
    not_read = work_with_state('work.not_read', None)
    inherited = ReadingList(
        id='reading_list.inherited',
        name='Inherited',
        works=[
            ReadingListItem(work='work.finished', work_obj=finished),
            ReadingListItem(
                work='work.did_not_finish', work_obj=did_not_finish
            ),
        ],
    )
    reading_list = ReadingList(
        id='reading_list.pruned',
        name='Pruned',
        works=[
            ReadingListItem(work='work.paused', work_obj=paused),
            ReadingListItem(work='work.not_read', work_obj=not_read),
        ],
        inherit_objs=[inherited],
        prune_read_items=True,
    )

    assert [item.work for item in reading_list.combined_works] == [
        'work.paused',
        'work.not_read',
    ]


def test_reading_list_cycle_is_linted_and_does_not_recurse_forever() -> None:
    """Ignore a repeated ancestor during expansion and report the cycle."""
    first = ReadingList(id='reading_list.first', name='First')
    second = ReadingList(
        id='reading_list.second',
        name='Second',
        works=[ReadingListItem(work='work.second')],
        inherit_objs=[first],
    )
    first.inherit_objs.append(second)

    assert first.combined_works == second.combined_works
    assert any(
        finding.id == 'reading-list-inheritance-cycle'
        for finding in first.linting_findings
    )


def test_book_counts_non_abridged_edition_read_in_another_book() -> None:
    """A non-abridged edition read elsewhere marks the work as read."""
    work = Work(id='work.test', title='Test Work', authors=[])
    translation = WorkEdition(
        id='work_edition.translation',
        title='Translated Edition',
        work='work.test',
        edition_type=WorkEditionType.TRANSLATION,
        work_obj=work,
        reading_session_objs=[
            ReadingSession(
                work_edition='work_edition.translation',
                book='book.translation',
                state=ReadingState.FINISHED,
            )
        ],
    )
    original = WorkEdition(
        id='work_edition.original',
        title='Original Edition',
        work='work.test',
        edition_type=WorkEditionType.ORIGINAL,
        work_obj=work,
    )
    work.edition_objs.extend([translation, original])
    book = Book(
        id='book.original',
        title='Original Book',
        work_edition_objs=[original],
    )

    assert work.reading_state == ReadingState.FINISHED
    assert book.read_count == 1


def test_reading_challenge_estimates_finish_from_matching_sessions() -> None:
    """Estimate using only dated finished sessions matching the challenge."""
    challenge = ReadingChallenge(
        name='Test challenge',
        spec='reading_session_started_after.test',
        goal=4,
        state=ReadingChallengeState.IN_PROGRESS,
        spec_obj=StartedAfterReadingSessionSpec(date=date(2026, 1, 1)),
    )
    reading_sessions = {
        'session.first': ReadingSession(
            work_edition='edition.first',
            book='book.test',
            state=ReadingState.FINISHED,
            startdate=date(2026, 1, 1),
            enddate=date(2026, 1, 3),
            work_edition_obj=WorkEdition(
                id='edition.first', title='First', work='work.first'
            ),
        ),
        'session.second': ReadingSession(
            work_edition='edition.second',
            book='book.test',
            state=ReadingState.FINISHED,
            startdate=date(2026, 1, 9),
            enddate=date(2026, 1, 11),
            work_edition_obj=WorkEdition(
                id='edition.second', title='Second', work='work.second'
            ),
        ),
        'session.outside_challenge': ReadingSession(
            work_edition='edition.outside',
            book='book.test',
            state=ReadingState.FINISHED,
            startdate=date(2025, 12, 1),
            enddate=date(2025, 12, 2),
            work_edition_obj=WorkEdition(
                id='edition.outside', title='Outside', work='work.outside'
            ),
        ),
    }

    assert challenge.get_estimate_finish_time(reading_sessions) == date(
        2026, 1, 21
    )


def test_reading_challenge_estimate_requires_two_dated_finished_sessions() -> (
    None
):
    """Ignore unfinished or undated sessions when checking estimate data."""
    challenge = ReadingChallenge(
        name='Test challenge',
        spec='reading_session_is_finished.test',
        goal=3,
        state=ReadingChallengeState.IN_PROGRESS,
        spec_obj=IsFinishedReadingSessionSpec(),
    )
    reading_sessions = {
        'session.dated': ReadingSession(
            work_edition='edition.dated',
            book='book.test',
            state=ReadingState.FINISHED,
            startdate=date(2026, 1, 1),
            enddate=date(2026, 1, 2),
            work_edition_obj=WorkEdition(
                id='edition.dated', title='Dated', work='work.dated'
            ),
        ),
        'session.undated': ReadingSession(
            work_edition='edition.undated',
            book='book.test',
            state=ReadingState.FINISHED,
            work_edition_obj=WorkEdition(
                id='edition.undated', title='Undated', work='work.undated'
            ),
        ),
    }

    assert challenge.get_estimate_finish_time(reading_sessions) is None


def test_reading_challenge_estimate_is_unavailable_when_closed() -> None:
    """Do not estimate a closed challenge that has not been reached."""
    sessions = {
        f'session.{index}': ReadingSession(
            work_edition=f'edition.{index}',
            book='book.test',
            state=ReadingState.FINISHED,
            startdate=date(2026, 1, index),
            enddate=date(2026, 1, index + 1),
            work_edition_obj=WorkEdition(
                id=f'edition.{index}',
                title=f'Work {index}',
                work=f'work.{index}',
            ),
        )
        for index in (1, 3, 5)
    }
    closed_challenge = ReadingChallenge(
        name='Closed challenge',
        spec='reading_session_is_finished.test',
        goal=4,
        state=ReadingChallengeState.CLOSED,
        spec_obj=IsFinishedReadingSessionSpec(),
    )

    assert closed_challenge.get_estimate_finish_time(sessions) is None


def test_reading_challenge_returns_finish_date_when_reached() -> None:
    """Return the goal-th finished session date, not the latest session date."""
    challenge = ReadingChallenge(
        name='Reached challenge',
        spec='reading_session_is_finished.test',
        goal=2,
        state=ReadingChallengeState.IN_PROGRESS,
        spec_obj=IsFinishedReadingSessionSpec(),
    )
    reading_sessions = {
        f'session.{index}': ReadingSession(
            work_edition=f'edition.{index}',
            book='book.test',
            state=ReadingState.FINISHED,
            startdate=date(2026, 1, index),
            enddate=date(2026, 1, index + 1),
            work_edition_obj=WorkEdition(
                id=f'edition.{index}',
                title=f'Work {index}',
                work=f'work.{index}',
            ),
        )
        for index in (5, 1, 3)
    }

    assert challenge.get_estimate_finish_time(reading_sessions) == date(
        2026, 1, 4
    )


def test_register_model_with_double_model() -> None:
    """Test if we get an error when registering a double model name."""

    class MyModel(ResourceBase): ...

    register_model('test_model')(MyModel)

    with pytest.raises(DoubleModelNameError):
        register_model('test_model')(MyModel)
