"""Tests for static page generation."""

import json
import re
from pathlib import Path

from relac.model import ChapterAnalysis, Work, WorkPart
from relac.relac import Relac
from relac.yaml_repo_loader import YamlRepoLoader


def test_work_edition_metadata_keeps_comma_lists_together(
    tmp_path: Path,
) -> None:
    """Render comma-separated translator and illustrator lists inline."""
    repo_path = tmp_path / 'repo'
    repo_path.mkdir()
    (repo_path / 'main.yml').write_text(
        'relac:\n  title: Test Library\n  owner: owner.test\n',
        encoding='utf-8',
    )
    (repo_path / 'owners.yml').write_text(
        'owner.test:\n  name: Test Owner\n',
        encoding='utf-8',
    )
    (repo_path / 'contributors.yml').write_text(
        'contributor.translator_one:\n  name: Translator One\n'
        'contributor.translator_two:\n  name: Translator Two\n'
        'contributor.illustrator_one:\n  name: Illustrator One\n'
        'contributor.illustrator_two:\n  name: Illustrator Two\n',
        encoding='utf-8',
    )
    (repo_path / 'works.yml').write_text(
        'work.example:\n  title: Example Work\n  authors: []\n',
        encoding='utf-8',
    )
    (repo_path / 'work_editions.yml').write_text(
        'work_edition.example:\n'
        '  title: Example Edition\n'
        '  work: work.example\n'
        '  translators:\n'
        '    - contributor.translator_one\n'
        '    - contributor.translator_two\n'
        '  illustrators:\n'
        '    - contributor.illustrator_one\n'
        '    - contributor.illustrator_two\n',
        encoding='utf-8',
    )

    relac = Relac(YamlRepoLoader(repo_path))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)
    page = (output / 'work_edition.example.html').read_text(
        encoding='utf-8',
    )

    for metadata, first, second in (
        ('Translators', 'translator_one', 'translator_two'),
        ('Illustrators', 'illustrator_one', 'illustrator_two'),
    ):
        pattern = (
            rf'<dt>{metadata}</dt>\s*<dd>\s*<span>'
            rf'<a href="contributor\.{first}\.html">[^<]+</a>, '
            rf'<a href="contributor\.{second}\.html">[^<]+</a>'
            rf'</span>\s*</dd>'
        )
        assert re.search(pattern, page) is not None


def test_label_color_is_rendered_on_resource_pages(tmp_path: Path) -> None:
    """Use a label's optional CSS color for resource-page label pills."""
    repo_path = tmp_path / 'repo'
    repo_path.mkdir()
    (repo_path / 'main.yml').write_text(
        'relac:\n  title: Test Library\n  owner: owner.test\n',
        encoding='utf-8',
    )
    (repo_path / 'owners.yml').write_text(
        'owner.test:\n  name: Test Owner\n',
        encoding='utf-8',
    )
    (repo_path / 'labels.yml').write_text(
        'label.colored:\n  name: Colored\n  color: "#abc123"\n'
        'label.default:\n  name: Default\n',
        encoding='utf-8',
    )
    (repo_path / 'contributors.yml').write_text(
        'contributor.example:\n'
        '  name: Example\n'
        '  labels:\n'
        '    - label.colored\n'
        '    - label.default\n',
        encoding='utf-8',
    )

    relac = Relac(YamlRepoLoader(repo_path))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    contributor_page = (output / 'contributor.example.html').read_text(
        encoding='utf-8'
    )
    assert (
        '<a class="detail-label-pill" href="label.colored.html" '
        'style="--label-color: #abc123;">Colored</a>'
    ) in contributor_page
    assert (
        '<a class="detail-label-pill" href="label.default.html">Default</a>'
    ) in contributor_page
    labels_page = (output / 'labels.html').read_text(encoding='utf-8')
    assert '<th scope="col">Color</th>' in labels_page
    assert (
        '<span class="detail-label-pill" style="--label-color: #abc123;">'
        '#abc123</span>'
    ) in labels_page


def test_generates_book_owner_detail_page(tmp_path: Path) -> None:
    """Generate an ownership page with owner, loan, and link details."""
    repo_path = tmp_path / 'repo'
    repo_path.mkdir()
    (repo_path / 'main.yml').write_text(
        'relac:\n  title: Test Library\n  owner: owner.daryl\n',
        encoding='utf-8',
    )
    (repo_path / 'owners.yml').write_text(
        'owner.daryl:\n  name: Daryl\nowner.library:\n  name: Library\n',
        encoding='utf-8',
    )
    (repo_path / 'books.yml').write_text(
        'book.stoner:\n'
        '  title: Stoner\n'
        '  links:\n'
        '    - title: Book reference\n'
        '      url: https://example.com/book\n'
        '      link_type: buy\n'
        '  owners:\n'
        '    - owner: owner.library\n'
        '      loans:\n'
        '        - loaned_to: owner.daryl\n'
        '          loaned_on: 2026-01-02\n'
        '          due_date: 2026-01-30\n'
        '          returned_on: 2026-01-29\n'
        '        - loaned_to: owner.daryl\n'
        '          loaned_on: 2026-02-01\n'
        '          due_date: 2026-03-01\n'
        '      link:\n'
        '        title: Loan record\n'
        '        url: https://example.com/loan\n'
        '    - owner: owner.daryl\n'
        '      since: 2020-01-01\n',
        encoding='utf-8',
    )

    relac = Relac(YamlRepoLoader(repo_path))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    ownership_page = output / 'book_owner.book.stoner.0.html'
    assert ownership_page.is_file()
    page_content = ownership_page.read_text(encoding='utf-8')
    assert '<dt>Book</dt>' in page_content
    assert 'href="book.stoner.html">Stoner</a>' in page_content
    assert 'Library' in page_content
    assert 'Loan history' in page_content
    assert 'Loaned to' in page_content
    assert 'Daryl' in page_content
    assert 'Returned' in page_content
    assert '2026-01-29' in page_content
    assert '2026-01-02' in page_content
    assert '2026-02-01' in page_content
    assert 'Due back' in page_content
    assert '2026-01-30' in page_content
    assert '2026-03-01' in page_content
    assert 'https://example.com/loan' in page_content
    assert 'Loan record' in page_content
    book_page = (output / 'book.stoner.html').read_text(encoding='utf-8')
    assert '<h3 class="table-card-title">Links</h3>' in book_page
    assert (
        '<a class="detail-link" href="https://example.com/book"'
        ' target="_blank" rel="noopener noreferrer">'
    ) in book_page
    assert '<span class="detail-link-title">Book reference</span>' in book_page
    assert '<span class="detail-link-type">Buy</span>' in book_page
    assert (
        'class="detail-link-url">https://example.com/book</span>' in book_page
    )
    assert book_page.rfind('<div class="card detail-links-card">') == (
        book_page.rfind('<div class="card')
    )
    assert '<th scope="col">Loaned to</th>' in book_page
    assert 'Daryl' in book_page
    assert 'Loaned on 2026-02-01' in book_page
    assert 'Due back 2026-03-01' in book_page
    assert '<th scope="col">Link</th>' in book_page
    assert 'href="https://example.com/loan"' in book_page
    assert 'Loan record' in book_page
    assert 'data-href="book_owner.book.stoner.0.html"' in book_page
    assert 'View details' not in book_page
    no_link_row = re.search(
        r'<tr data-href="book_owner\.book\.stoner\.1\.html">(.*?)</tr>',
        book_page,
        re.DOTALL,
    )
    assert no_link_row is not None
    cells = re.findall(
        r'<td(?: [^>]*)?>(.*?)</td>', no_link_row.group(1), re.DOTALL
    )
    assert len(cells) == 6
    assert not cells[-1].strip()


def _assert_owner_books_table(owner_page: str) -> None:
    owner_books_table = re.search(
        r'<table id="books-table".*?</table>', owner_page, re.DOTALL
    )
    assert owner_books_table is not None
    assert re.findall(
        r'<th scope="col"(?: [^>]*)?>(.*?)</th>',
        owner_books_table.group(),
    ) == [
        'Title',
        'Author',
        'ISBN',
        'Medium and format',
        'Location',
        'Since',
        'Loaned to',
        'Ownership link',
        'Note',
    ]
    assert (
        '<th scope="col" data-sort-type="date" data-filter-type="date">'
        'Since</th>'
    ) in owner_books_table.group()
    assert '<a href="contributor.author.html">Book Author</a>' in (
        owner_books_table.group()
    )
    assert '<pre>978-0-306-40615-7</pre>' in owner_books_table.group()
    assert 'Print' in owner_books_table.group()
    assert 'Paperback' in owner_books_table.group()
    assert (
        '<a href="book_location.shelf.html">Home bookshelf</a>'
        in owner_books_table.group()
    )
    assert '<a href="owner.daryl.html">Daryl</a>' in owner_books_table.group()
    assert 'Loaned on 2020-02-01' in owner_books_table.group()
    assert 'Due back 2020-03-01' in owner_books_table.group()
    assert 'Page 6 is missing.' in owner_books_table.group()
    assert (
        '<time datetime="2020-01-02" data-local-date>2020-01-02</time>'
    ) in owner_books_table.group()
    no_date_row = re.search(
        r'<tr data-href="book_owner\.book\.without_since\.0\.html"[^>]*>'
        r'(.*?)</tr>',
        owner_page,
        re.DOTALL,
    )
    assert no_date_row is not None
    no_date_cells = re.findall(
        r'<td(?: [^>]*)?>(.*?)</td>', no_date_row.group(1), re.DOTALL
    )
    assert no_date_cells[4].strip() == ''
    assert no_date_cells[5].strip() == ''
    assert (
        'href="https://example.com/ownership" target="_blank" '
        'rel="noopener noreferrer">Ownership record</a>'
    ) in owner_books_table.group()
    assert 'data-href="book_owner.book.stoner.0.html"' in owner_page


def test_ownership_note_appears_in_book_and_owner_tables(
    tmp_path: Path,
) -> None:
    """Display an ownership note in both related tables."""
    repo_path = tmp_path / 'repo'
    repo_path.mkdir()
    (repo_path / 'main.yml').write_text(
        'relac:\n  title: Test Library\n  owner: owner.daryl\n',
        encoding='utf-8',
    )
    (repo_path / 'owners.yml').write_text(
        'owner.daryl:\n  name: Daryl\nowner.library:\n  name: Library\n',
        encoding='utf-8',
    )
    (repo_path / 'book_locations.yml').write_text(
        'book_location.shelf:\n'
        '  name: Home bookshelf\n'
        '  location_type: physical\n'
        '  address: Living room shelf\n',
        encoding='utf-8',
    )
    (repo_path / 'contributors.yml').write_text(
        'contributor.author:\n  name: Book Author\n',
        encoding='utf-8',
    )
    (repo_path / 'works.yml').write_text(
        'work.stoner:\n  title: Stoner\n  authors:\n    - contributor.author\n',
        encoding='utf-8',
    )
    (repo_path / 'work_editions.yml').write_text(
        'work_edition.stoner:\n  title: Stoner Edition\n  work: work.stoner\n',
        encoding='utf-8',
    )
    (repo_path / 'books.yml').write_text(
        'book.stoner:\n'
        '  title: Stoner\n'
        '  isbn13: 9780306406157\n'
        '  medium: print\n'
        '  format: paperback\n'
        '  work_editions:\n'
        '    - work_edition.stoner\n'
        '  owners:\n'
        '    - owner: owner.library\n'
        '      note: Page 6 is missing.\n'
        '      since: 2020-01-02\n'
        '      location: book_location.shelf\n'
        '      loans:\n'
        '        - loaned_to: owner.daryl\n'
        '          loaned_on: 2020-02-01\n'
        '          due_date: 2020-03-01\n'
        '      link:\n'
        '        title: Ownership record\n'
        '        url: https://example.com/ownership\n'
        'book.without_since:\n'
        '  title: No ownership date\n'
        '  owners:\n'
        '    - owner: owner.library\n',
        encoding='utf-8',
    )

    relac = Relac(YamlRepoLoader(repo_path))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    book_page = (output / 'book.stoner.html').read_text(encoding='utf-8')
    owner_page = (output / 'owner.library.html').read_text(encoding='utf-8')
    ownership_page = (output / 'book_owner.book.stoner.0.html').read_text(
        encoding='utf-8'
    )
    assert '<th scope="col">Note</th>' in book_page
    assert 'Page 6 is missing.' in book_page
    assert (
        '<time datetime="2020-01-02" data-local-date>2020-01-02</time>'
    ) in book_page
    assert re.search(
        r'<header class="table-card-header">\s*'
        r'<h3 class="table-card-title">Ownership</h3>\s*'
        r'<div class="table-card-actions"></div>\s*</header>',
        book_page,
    )
    book_ownership_table = re.search(
        r'<table id="book-ownership-table" class="resources" data-sortable>'
        r'(.*?)</table>',
        book_page,
        re.DOTALL,
    )
    assert book_ownership_table is not None
    assert re.findall(
        r'<th scope="col">(.*?)</th>', book_ownership_table.group(1)
    ) == ['Owner', 'Location', 'Since', 'Loaned to', 'Link', 'Note']
    assert (
        '<td data-filter-values=\'["Page 6 is missing."]\'>'
        'Page 6 is missing.</td>'
    ) in book_ownership_table.group(1)
    _assert_owner_books_table(owner_page)
    no_date_book_page = (output / 'book.without_since.html').read_text(
        encoding='utf-8'
    )
    no_date_book_row = re.search(
        r'<tr data-href="book_owner\.book\.without_since\.0\.html">'
        r'(.*?)</tr>',
        no_date_book_page,
        re.DOTALL,
    )
    assert no_date_book_row is not None
    no_date_book_cells = re.findall(
        r'<td(?: [^>]*)?>(.*?)</td>', no_date_book_row.group(1), re.DOTALL
    )
    assert no_date_book_cells[1].strip() == ''
    assert no_date_book_cells[2].strip() == ''
    assert '<dt>Note</dt>' in ownership_page
    assert 'Page 6 is missing.' in ownership_page


def test_owner_detail_page_shows_borrowed_and_lent_books(  # noqa: PLR0915
    tmp_path: Path,
) -> None:
    """Show loan counterparties, dates, and status on the owner page."""
    repo_path = tmp_path / 'repo'
    repo_path.mkdir()
    (repo_path / 'main.yml').write_text(
        'relac:\n'
        '  title: Test Library\n'
        '  owner: owner.daryl\n'
        '  dashboard_extra_loan_lists:\n'
        '    - owner.alex\n'
        '    - owner.taylor\n',
        encoding='utf-8',
    )
    (repo_path / 'owners.yml').write_text(
        'owner.daryl:\n  name: Daryl\n'
        'owner.library:\n  name: Library\n'
        'owner.alex:\n  name: Alex\n'
        'owner.taylor:\n  name: Taylor\n',
        encoding='utf-8',
    )
    (repo_path / 'books.yml').write_text(
        'book.borrowed:\n'
        '  title: Borrowed book\n'
        '  owners:\n'
        '    - owner: owner.library\n'
        '      loans:\n'
        '        - loaned_to: owner.daryl\n'
        '          loaned_on: 2026-01-02\n'
        '          due_date: 2026-01-30\n'
        '          returned_on: 2026-01-29\n'
        'book.borrowed_active:\n'
        '  title: Active borrowed book\n'
        '  owners:\n'
        '    - owner: owner.library\n'
        '      loans:\n'
        '        - loaned_to: owner.daryl\n'
        '          loaned_on: 2026-02-02\n'
        '          due_date: 2026-02-20\n'
        'book.lent:\n'
        '  title: Lent book\n'
        '  owners:\n'
        '    - owner: owner.daryl\n'
        '      loans:\n'
        '        - loaned_to: owner.alex\n'
        '          loaned_on: 2026-02-01\n'
        '          due_date: 2026-03-01\n'
        'book.borrowed_by_taylor:\n'
        '  title: Taylor borrowed book\n'
        '  owners:\n'
        '    - owner: owner.library\n'
        '      loans:\n'
        '        - loaned_to: owner.taylor\n'
        '          loaned_on: 2026-03-01\n'
        '          due_date: 2026-03-15\n',
        encoding='utf-8',
    )

    relac = Relac(YamlRepoLoader(repo_path))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    index_page = (output / 'index.html').read_text(encoding='utf-8')
    homepage_table_match = re.search(
        r'<table id="borrowed-loans-table".*?</table>',
        index_page,
        re.DOTALL,
    )
    assert homepage_table_match is not None
    homepage_table = homepage_table_match.group()
    assert 'Active borrowed book' in homepage_table
    assert 'Borrowed book' not in homepage_table
    assert '2026-02-02' in homepage_table
    assert '2026-01-29' not in homepage_table
    assert '<td>Returned</td>' not in homepage_table
    assert 'Active' in homepage_table

    extra_homepage_table_match = re.search(
        r'<table id="borrowed-loans-table-1".*?</table>',
        index_page,
        re.DOTALL,
    )
    assert extra_homepage_table_match is not None
    extra_homepage_table = extra_homepage_table_match.group()
    assert 'Lent book' in extra_homepage_table
    assert 'Borrowed book' not in extra_homepage_table
    assert '2026-02-01' in extra_homepage_table

    second_extra_homepage_table_match = re.search(
        r'<table id="borrowed-loans-table-2".*?</table>',
        index_page,
        re.DOTALL,
    )
    assert second_extra_homepage_table_match is not None
    second_extra_homepage_table = second_extra_homepage_table_match.group()
    assert 'Taylor borrowed book' in second_extra_homepage_table
    assert '2026-03-01' in second_extra_homepage_table

    owner_page = (output / 'owner.daryl.html').read_text(encoding='utf-8')
    borrowed_table_match = re.search(
        r'<table id="borrowed-loans-table".*?</table>',
        owner_page,
        re.DOTALL,
    )
    assert borrowed_table_match is not None
    borrowed_section = borrowed_table_match.group()
    assert 'class="resources" data-sortable' in borrowed_section
    assert (
        '<th scope="col" data-sort-type="date" data-filter-type="date">'
        'Loaned on</th>'
    ) in borrowed_section
    assert (
        '<th scope="col" data-sort-type="date" data-filter-type="date">'
        'Due back</th>'
    ) in borrowed_section
    assert (
        '<th scope="col" data-sort-type="date" data-filter-type="date">'
        'Returned on</th>'
    ) in borrowed_section
    assert 'Borrowed book' in borrowed_section
    assert 'href="owner.library.html">Library</a>' in borrowed_section
    assert (
        '<time datetime="2026-01-02" data-local-date>2026-01-02</time>'
        in borrowed_section
    )
    assert (
        '<time datetime="2026-01-30" data-local-date>2026-01-30</time>'
        in borrowed_section
    )
    assert (
        '<time datetime="2026-01-29" data-local-date>2026-01-29</time>'
        in borrowed_section
    )
    assert 'Returned' in borrowed_section

    lent_table_match = re.search(
        r'<table id="lent-loans-table".*?</table>',
        owner_page,
        re.DOTALL,
    )
    assert lent_table_match is not None
    lent_section = lent_table_match.group()
    assert 'class="resources" data-sortable' in lent_section
    assert 'Lent book' in lent_section
    assert 'href="owner.alex.html">Alex</a>' in lent_section
    assert (
        '<time datetime="2026-02-01" data-local-date>2026-02-01</time>'
        in lent_section
    )
    assert (
        '<time datetime="2026-03-01" data-local-date>2026-03-01</time>'
        in lent_section
    )
    assert 'Not returned' in lent_section
    assert 'Active' in lent_section


def test_generates_book_location_pages_and_resolves_owned_books(
    tmp_path: Path,
) -> None:
    """Render reusable book locations and their associated books."""
    repo_path = tmp_path / 'repo'
    repo_path.mkdir()
    (repo_path / 'main.yml').write_text(
        'relac:\n  title: Test Library\n  owner: owner.daryl\n',
        encoding='utf-8',
    )
    (repo_path / 'owners.yml').write_text(
        'owner.daryl:\n  name: Daryl\n',
        encoding='utf-8',
    )
    (repo_path / 'book_locations.yml').write_text(
        'book_location.shelf:\n'
        '  name: Home bookshelf\n'
        '  location_type: physical\n'
        '  address: Living room, second shelf\n'
        'book_location.ebooks:\n'
        '  name: Ebook library\n'
        '  location_type: ebook\n'
        '  path: ~/Books/ebooks\n'
        'book_location.audiobooks:\n'
        '  name: Audiobook library\n'
        '  location_type: audiobook\n'
        '  path: ~/Books/audiobooks\n'
        'book_location.web:\n'
        '  name: Online library\n'
        '  location_type: web\n'
        '  url: https://example.com/library\n',
        encoding='utf-8',
    )
    (repo_path / 'books.yml').write_text(
        'book.stoner:\n'
        '  title: Stoner\n'
        '  owners:\n'
        '    - owner: owner.daryl\n'
        '      location: book_location.shelf\n'
        'book.second:\n'
        '  title: Second book\n'
        '  owners:\n'
        '    - owner: owner.daryl\n'
        '      location: book_location.shelf\n'
        'book.ebook:\n'
        '  title: Ebook\n'
        '  owners:\n'
        '    - owner: owner.daryl\n'
        '      location: book_location.ebooks\n'
        'book.audiobook:\n'
        '  title: Audiobook\n'
        '  owners:\n'
        '    - owner: owner.daryl\n'
        '      location: book_location.audiobooks\n'
        'book.web:\n'
        '  title: Web book\n'
        '  owners:\n'
        '    - owner: owner.daryl\n'
        '      location: book_location.web\n',
        encoding='utf-8',
    )

    relac = Relac(YamlRepoLoader(repo_path))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    locations_page = (output / 'book-locations.html').read_text(
        encoding='utf-8'
    )
    assert 'Book locations' in locations_page
    assert re.search(
        r'<header class="table-card-header">\s*'
        r'<h3 class="table-card-title">Book locations</h3>\s*'
        r'<div class="table-card-actions"></div>\s*</header>',
        locations_page,
    )
    location_table = re.search(
        r'<table id="book-locations-table" class="resources" data-sortable>'
        r'(.*?)</table>',
        locations_page,
        re.DOTALL,
    )
    assert location_table is not None
    assert (
        '<th scope="col" class="center fit-content" data-sort-type="number" '
        'data-filter-type="number">Books</th>'
    ) in location_table.group()
    assert 'data-filter-values=\'["Home bookshelf"]\'' in (
        location_table.group()
    )
    assert 'data-sort-value="2" data-filter-values=\'[2]\'>2</td>' in (
        location_table.group()
    )
    assert 'data-href="book_location.shelf.html"' in locations_page
    assert 'Living room, second shelf' in locations_page

    shelf_page = (output / 'book_location.shelf.html').read_text(
        encoding='utf-8'
    )
    assert 'Books at this location' in shelf_page
    assert 'Stoner' in shelf_page
    assert 'Second book' in shelf_page
    assert 'book-locations.html' in shelf_page

    web_page = (output / 'book_location.web.html').read_text(encoding='utf-8')
    assert (
        'href="https://example.com/library" target="_blank" '
        'rel="noopener noreferrer"'
    ) in web_page
    for location_id, location_value in (
        ('ebooks', '~/Books/ebooks'),
        ('audiobooks', '~/Books/audiobooks'),
    ):
        location_page = (
            output / f'book_location.{location_id}.html'
        ).read_text(encoding='utf-8')
        assert location_value in location_page

    book_page = (output / 'book.stoner.html').read_text(encoding='utf-8')
    assert '<th scope="col">Location</th>' in book_page
    assert 'href="book_location.shelf.html">Home bookshelf</a>' in book_page
    owner_page = (output / 'book_owner.book.stoner.0.html').read_text(
        encoding='utf-8'
    )
    assert 'href="book_location.shelf.html">Home bookshelf</a>' in owner_page


def test_generates_browser_settings_page(tmp_path: Path) -> None:
    """Generate the browser settings page and link to it from the header."""
    relac = Relac(YamlRepoLoader(Path(__file__).parent / 'simple_project'))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    settings_page = (output / 'settings.html').read_text(encoding='utf-8')
    index_page = (output / 'index.html').read_text(encoding='utf-8')

    assert 'href="settings.html" aria-label="Settings"' in index_page
    assert '<h2 id="settings-title">Browser settings</h2>' in settings_page
    assert 'class="settings-clear-all"' in settings_page
    assert 'static/settings.js' in settings_page
    assert (output / 'static' / 'settings.js').is_file()


def test_book_page_includes_isbn_details_popup(tmp_path: Path) -> None:
    """Include the book's authors and ISBN-13/ISBN-10 formats in its popup."""
    relac = Relac(YamlRepoLoader(Path(__file__).parent / 'simple_project'))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    book_page = (
        output / 'book.john_williams__stoner__vintage_classic_red_spine.html'
    ).read_text(encoding='utf-8')

    assert 'class="isbn-popup-trigger"' in book_page
    assert 'class="detail-fact detail-fact--isbn"' in book_page
    assert 'aria-labelledby="isbn-details-title"' in book_page
    assert 'Stoner' in book_page
    assert 'John Willams' in book_page
    assert 'isbn-popup-translators' not in book_page
    assert 'isbn-popup-illustrators' not in book_page
    assert '978-0-09-956154-5' in book_page
    assert '9780099561545' in book_page
    assert '0-09-956154-9' in book_page
    assert '0099561549' in book_page


def test_collection_and_owner_detail_pages_include_books_charts(
    tmp_path: Path,
) -> None:
    """Render the Books chart for collection and owner book tables."""
    relac = Relac(YamlRepoLoader(Path(__file__).parent / 'simple_project'))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    detail_pages = {
        'collection.penguin_clothbound_classics.html': (
            'collection-books-chart',
        ),
        'owner.daryl.html': ('owner-books-chart',),
    }
    expected_dimensions = (
        'contributors',
        'illustrators',
        'translators',
        'publisher',
        'imprint',
        'medium',
        'format',
        'language',
        'works',
        'availability',
        'owned',
        'reading-state',
        'works-read',
        'rating',
    )
    for page_name, (chart_id,) in detail_pages.items():
        page = (output / page_name).read_text(encoding='utf-8')
        chart_panel = re.search(
            r'<details class="card entity-distribution-chart-card"[^>]*>',
            page,
        )
        assert chart_panel is not None
        assert ' open' not in chart_panel.group()
        assert f'id="{chart_id}"' in page
        assert 'data-distribution-table="books-table"' in page
        assert 'static/entity-distribution-chart.js' in page
        for dimension in expected_dimensions:
            assert f'<option value="{dimension}"' in page
        assert '<option value="works">Work editions per book</option>' in page

        books_table = re.search(
            r'<table id="books-table".*?</table>', page, re.DOTALL
        )
        assert books_table is not None
        assert "data-chart-values='" in books_table.group()
        assert page.index(chart_panel.group()) < page.index(books_table.group())

    owner_page = (output / 'owner.daryl.html').read_text(encoding='utf-8')
    assert 'Books borrowed by Daryl Stark' in owner_page
    assert 'href="owner.library.html">Library</a>' in owner_page
    assert '2026-09-01' in owner_page
    assert '2026-09-15' in owner_page
    assert '2026-09-12' in owner_page
    assert 'Books lent by Daryl Stark' in owner_page
    assert (
        'href="owner.example_borrower.html">Example borrower</a>' in owner_page
    )
    assert '2026-11-20' in owner_page
    assert '2026-12-20' in owner_page


def test_contributor_series_and_reading_list_detail_pages_include_works_charts(
    tmp_path: Path,
) -> None:
    """Render the Works chart on detail pages with work tables."""
    relac = Relac(YamlRepoLoader(Path(__file__).parent / 'simple_project'))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    detail_pages = {
        'contributor.freida_mcfadden.html': 'contributor-works-chart',
        'series.the_housemaid.html': 'series-works-chart',
        'reading_list.my_reading_list.html': 'reading-list-works-chart',
    }
    expected_dimensions = (
        'authors',
        'structure',
        'category',
        'primary-genre',
        'series',
        'language',
        'original-language',
        'rating',
        'reading-state',
        'availability',
    )
    for page_name, chart_id in detail_pages.items():
        page = (output / page_name).read_text(encoding='utf-8')
        chart_panel = re.search(
            r'<details class="card entity-distribution-chart-card"[^>]*>',
            page,
        )
        assert chart_panel is not None
        assert ' open' not in chart_panel.group()
        assert f'id="{chart_id}"' in page
        assert 'data-distribution-table="works-table"' in page
        assert 'static/entity-distribution-chart.js' in page
        for chart_type in ('bar', 'pie'):
            assert f'<option value="{chart_type}"' in page
        for dimension in expected_dimensions:
            assert f'<option value="{dimension}"' in page

        works_table = re.search(
            r'<table id="works-table".*?</table>', page, re.DOTALL
        )
        assert works_table is not None
        chart_values = re.findall(
            r"data-chart-values='([^']+)'",
            works_table.group(),
        )
        assert chart_values
        assert all(
            set(expected_dimensions).issubset(json.loads(values))
            for values in chart_values
        )
        assert page.index(chart_panel.group()) < page.index(works_table.group())


def test_contributor_detail_page_lists_books(tmp_path: Path) -> None:
    """List books containing works by the contributor."""
    relac = Relac(YamlRepoLoader(Path(__file__).parent / 'simple_project'))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    page = (output / 'contributor.freida_mcfadden.html').read_text(
        encoding='utf-8'
    )

    assert 'Books with this contributor' in page
    assert (
        'data-href="book.freida_mcfadden__the_housemaids_wedding.html"' in page
    )


def test_contributors_overview_shows_work_and_book_counts(
    tmp_path: Path,
) -> None:
    """Show combined work-role and book counts in the contributors table."""
    relac = Relac(YamlRepoLoader(Path(__file__).parent / 'simple_project'))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    page = (output / 'contributors.html').read_text(encoding='utf-8')
    header = re.search(r'<thead>.*?</thead>', page, re.DOTALL)
    assert header is not None
    headers = re.findall(r'<th\b[^>]*>(.*?)</th>', header.group())
    assert headers.index('Books') == headers.index('Works') + 1

    freida_row = re.search(
        r'<tr data-href="contributor\.freida_mcfadden\.html".*?</tr>',
        page,
        re.DOTALL,
    )
    assert freida_row is not None
    cells = re.findall(r'<td\b.*?>(.*?)</td>', freida_row.group(), re.DOTALL)
    assert '<pre>5</pre>' in cells[6]
    assert '<pre>1</pre>' in cells[7]


def test_isbn_details_popup_includes_translators_illustrators_and_language(
    tmp_path: Path,
) -> None:
    """Include optional edition contributors and the language badge."""
    repo_path = tmp_path / 'repo'
    repo_path.mkdir()
    (repo_path / 'main.yml').write_text(
        'relac:\n  title: Test Library\n',
        encoding='utf-8',
    )
    (repo_path / 'contributors.yml').write_text(
        'contributor.author:\n'
        '  name: Book Author\n'
        'contributor.translator:\n'
        '  name: Book Translator\n'
        'contributor.illustrator:\n'
        '  name: Book Illustrator\n',
        encoding='utf-8',
    )
    (repo_path / 'works.yml').write_text(
        'work.example:\n'
        '  title: Example Work\n'
        '  authors:\n'
        '    - contributor.author\n',
        encoding='utf-8',
    )
    (repo_path / 'work_editions.yml').write_text(
        'work_edition.example:\n'
        '  title: Example Edition\n'
        '  work: work.example\n'
        '  language: en\n'
        '  translators:\n'
        '    - contributor.translator\n'
        '  illustrators:\n'
        '    - contributor.illustrator\n',
        encoding='utf-8',
    )
    (repo_path / 'books.yml').write_text(
        'book.example:\n'
        '  title: Example Book\n'
        '  isbn13: 9780306406157\n'
        '  work_editions:\n'
        '    - work_edition.example\n',
        encoding='utf-8',
    )

    relac = Relac(YamlRepoLoader(repo_path))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    book_page = (output / 'book.example.html').read_text(encoding='utf-8')

    assert 'Book Author' in book_page
    assert 'Book Translator' in book_page
    assert 'Book Illustrator' in book_page
    assert 'isbn-popup-translators' in book_page
    assert 'isbn-popup-illustrators' in book_page
    assert 'isbn-language-badge' in book_page
    assert re.search(
        r'<div class="isbn-popup-title-row">\s*'
        r'<h3 class="isbn-popup-book-title">Example Book</h3>\s*'
        r'<span class="isbn-language-badge">\s*English\s*</span>\s*</div>',
        book_page,
    )


def test_isbn_details_popup_handles_isbn13_without_isbn10(
    tmp_path: Path,
) -> None:
    """Show unavailable ISBN-10 values for an ISBN-13 that has no equivalent."""
    repo_path = tmp_path / 'repo'
    repo_path.mkdir()
    (repo_path / 'main.yml').write_text(
        'relac:\n  title: Test Library\n',
        encoding='utf-8',
    )
    (repo_path / 'books.yml').write_text(
        'book.example:\n  title: Example Book\n  isbn13: 9791090636071\n',
        encoding='utf-8',
    )

    relac = Relac(YamlRepoLoader(repo_path))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    book_page = (output / 'book.example.html').read_text(encoding='utf-8')

    assert '979-10-90636-07-1' in book_page
    assert '9791090636071' in book_page
    assert book_page.count('Not available') == 2


def test_structured_character_names_in_static_pages(tmp_path: Path) -> None:
    """Render, sort and index structured names throughout the site."""
    repo = tmp_path / 'repo'
    repo.mkdir()
    (repo / 'main.yml').write_text(
        'relac:\n  title: Test Library\n'
        'contributor.author:\n  name: Author\n'
        'character.anna:\n'
        '  first_name: Anna\n  middle_names: Aleksandra\n'
        '  patronymic: Ivanovna\n  surname_prefix: de\n'
        '  last_name: Smirnova\n  maiden_name: Petrova\n'
        '  titles: [Dr.]\n  nicknames: [Anya]\n'
        'character.plato:\n  first_name: Plato\n'
        'work.example:\n  title: Example\n  authors: [contributor.author]\n'
        '  characters:\n    - character: character.anna\n'
        '      note: A note.\n'
        '  narrator:\n    perspective: third-person-limited\n'
        '    character: character.anna\n'
        'quote.example:\n  quote: Hello\n  contributor: contributor.author\n'
        '  character: character.anna\n  work: work.example\n',
        encoding='utf-8',
    )
    relac = Relac(YamlRepoLoader(repo))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    index = (output / 'characters.html').read_text(encoding='utf-8')
    assert 'data-sort-value="Smirnova"' in index
    assert 'data-sort-value="Plato"' in index
    assert 'Dr. Anna Aleksandra Ivanovna de Smirnova' in index
    for field in (
        'First name',
        'Middle names',
        'Patronymic',
        'Surname prefix',
        'Last name',
        'Titles',
    ):
        assert f'<th scope="col">{field}</th>' in index
    for value in ('Anna', 'Aleksandra', 'Ivanovna', 'de', 'Smirnova', 'Dr.'):
        assert f'<td>{value}</td>' in index
    detail = (output / 'character.anna.html').read_text(encoding='utf-8')
    assert 'Dr. Anna Aleksandra Ivanovna de Smirnova' in detail
    assert '<dt>First name</dt>' in detail
    assert '<dd>Anna</dd>' in detail
    assert '<dt>Middle names</dt>' in detail
    assert '<dd>Aleksandra</dd>' in detail
    assert '<dt>Patronymic</dt>' in detail
    assert '<dd>Ivanovna</dd>' in detail
    assert '<dt>Surname prefix</dt>' in detail
    assert '<dd>de</dd>' in detail
    assert '<dt>Last name</dt>' in detail
    assert '<dd>Smirnova</dd>' in detail
    assert '<dt>Titles</dt>' in detail
    assert '<dd>Dr.</dd>' in detail
    assert '<dd>Petrova</dd>' in detail
    analysis = (
        output / 'literary_analysis_characters.work.example.html'
    ).read_text(encoding='utf-8')
    assert 'data-sort-value="Smirnova"' in analysis
    assert analysis.count('Dr. Anna Aleksandra Ivanovna de Smirnova') >= 2
    for field in (
        'First name',
        'Middle names',
        'Patronymic',
        'Surname prefix',
        'Last name',
        'Titles',
    ):
        assert f'<th scope="col">{field}</th>' in analysis
    for value in ('Anna', 'Aleksandra', 'Ivanovna', 'de', 'Smirnova', 'Dr.'):
        assert f'<td>{value}</td>' in analysis
    quotes = (output / 'literary_analysis_quotes.work.example.html').read_text(
        encoding='utf-8'
    )
    assert 'Dr. Anna Aleksandra Ivanovna de Smirnova' in quotes
    search = json.loads((output / 'search-index.json').read_text())
    entry = next(
        item for item in search['items'] if item['type'] == 'Character'
    )
    assert entry['title'] == 'Dr. Anna Aleksandra Ivanovna de Smirnova'
    assert 'Petrova' in entry['searchText']
    assert 'Anya' in entry['searchText']


def test_character_and_location_detail_breadcrumbs(tmp_path: Path) -> None:
    """Include the character or location index in detail breadcrumbs."""
    relac = Relac(YamlRepoLoader(Path(__file__).parent / 'simple_project'))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    character_page = (output / 'character.william_stoner.html').read_text(
        encoding='utf-8'
    )
    assert re.search(
        r'<nav class="breadcrumbs".*?'
        r'<a href="works.html">Works</a>.*?'
        r'<a href="characters.html">Characters</a>.*?'
        r'<span aria-current="page">William Stoner</span>.*?</nav>',
        character_page,
        re.DOTALL,
    )

    location_page = (output / 'location.university_missouri.html').read_text(
        encoding='utf-8'
    )
    assert re.search(
        r'<nav class="breadcrumbs".*?'
        r'<a href="works.html">Works</a>.*?'
        r'<a href="locations.html">Locations</a>.*?'
        r'<span aria-current="page">University of Missouri</span>.*?</nav>',
        location_page,
        re.DOTALL,
    )


def test_work_locations_page_maps_only_locations_with_coordinates(
    tmp_path: Path,
) -> None:
    """Render a map with only locations that include coordinates."""
    relac = Relac(YamlRepoLoader(Path(__file__).parent / 'simple_project'))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    page = (
        output / 'literary_analysis_locations.work.john_williams__stoner.html'
    ).read_text(encoding='utf-8')
    assert 'id="work-locations-map"' in page
    assert '"name": "University of Missouri"' in page
    assert '"id": "location.university_missouri"' in page
    assert '"description": "A University in Missouri"' in page
    assert '"latitude": 38.9404' in page
    assert '"longitude": -92.3277' in page
    assert '"name": "Missouri"' not in page
    assert 'class="locations-map-fullscreen"' in page
    assert 'data-map-location-id="location.university_missouri"' in page
    assert 'aria-label="Show University of Missouri on map"' in page
    assert 'aria-label="Show Missouri on map"' not in page
    assert 'class="location-map-action-spacer"' in page
    assert (output / 'static' / 'literary-analysis-locations-map.js').is_file()

    location_page = (output / 'location.university_missouri.html').read_text(
        encoding='utf-8'
    )
    assert '<dt>Coordinates</dt>' in location_page
    assert '<dd>38.9404, -92.3277</dd>' in location_page


def test_character_nicknames_are_rendered_on_work_character_page(
    tmp_path: Path,
) -> None:
    """Render character nicknames in the work's character table."""
    relac = Relac(YamlRepoLoader(Path(__file__).parent / 'simple_project'))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    character_page = (output / 'character.william_stoner.html').read_text(
        encoding='utf-8'
    )
    assert '<dt>Nicknames</dt>' in character_page
    assert 'Will, Bill, Stoner' in character_page

    work_characters_page = (
        output / 'literary_analysis_characters.work.john_williams__stoner.html'
    ).read_text(encoding='utf-8')
    assert '<th scope="col">Nicknames</th>' in work_characters_page
    assert 'Will, Bill, Stoner' in work_characters_page


def test_work_characters_page_labels_narrator_metadata(
    tmp_path: Path,
) -> None:
    """Render the Characters title and explicit narrator metadata labels."""
    relac = Relac(YamlRepoLoader(Path(__file__).parent / 'simple_project'))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    page = (
        output / 'literary_analysis_characters.work.john_williams__stoner.html'
    ).read_text(encoding='utf-8')

    assert (
        '<h2 class="table-card-title" id="characters-title">Characters</h2>'
        in page
    )
    assert '<p class="detail-kind">Narrator</p>' not in page
    assert (
        '<p class="detail-kind" id="characters-title">Characters</p>'
        not in page
    )
    assert '<dt>Perspective</dt>' in page
    assert '<dt>Narrator character</dt>' in page
    assert '<dt>Reliable narrator</dt>' in page
    assert '<dt>Character</dt>' not in page
    assert '<dt>Reliable</dt>' not in page
    assert 'aria-label="Character note"' in page
    assert '<p>The narration stays close to William.</p>' in page


def test_character_nicknames_are_rendered(tmp_path: Path) -> None:
    """Render character nicknames on detail and index pages."""
    repo_path = tmp_path / 'repo'
    repo_path.mkdir()
    (repo_path / 'main.yml').write_text(
        'relac:\n'
        '  title: Test Library\n'
        '  owner: owner.test\n'
        'owner.test:\n'
        '  name: Test Owner\n'
        'character.with_nicknames:\n'
        '  name: Example Character\n'
        '  nicknames:\n'
        '    - Ace\n'
        '    - "A & B"\n'
        'character.without_nicknames:\n'
        '  name: Another Character\n',
        encoding='utf-8',
    )

    relac = Relac(YamlRepoLoader(repo_path))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    character_page = (output / 'character.with_nicknames.html').read_text(
        encoding='utf-8'
    )
    assert '<dt>Nicknames</dt>' in character_page
    assert 'Ace, A &amp; B' in character_page

    characters_page = (output / 'characters.html').read_text(encoding='utf-8')
    assert '<th scope="col">Nicknames</th>' in characters_page
    assert 'Ace, A &amp; B' in characters_page
    assert 'character.without_nicknames.html' in characters_page


def test_work_character_notes_render_below_the_row(tmp_path: Path) -> None:
    """Render character notes as full-width rows below their characters."""
    repo_path = tmp_path / 'repo'
    repo_path.mkdir()
    (repo_path / 'main.yml').write_text(
        'relac:\n'
        '  title: Test Library\n'
        '  owner: owner.test\n'
        'owner.test:\n'
        '  name: Test Owner\n'
        'character.first:\n'
        '  name: First Character\n'
        'character.second:\n'
        '  name: Second Character\n'
        'character.third:\n'
        '  name: Third Character\n'
        'work.example:\n'
        '  title: Example Work\n'
        '  authors: []\n'
        '  characters:\n'
        '    - character: character.first\n'
        '      note: "A lengthy **bold** note & its details."\n'
        '    - character: character.second\n'
        '      note: Another note.\n'
        '    - character: character.third\n',
        encoding='utf-8',
    )

    relac = Relac(YamlRepoLoader(repo_path))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    page = (
        output / 'literary_analysis_characters.work.example.html'
    ).read_text(encoding='utf-8')
    assert '<th scope="col">Note</th>' not in page
    assert re.search(
        r'<button class="character-note-toggle".*?'
        r'data-row-detail-toggle.*?aria-expanded="false".*?'
        r'aria-controls="character-note-1".*?'
        r'aria-label="Expand note for First Character".*?</button>',
        page,
        re.DOTALL,
    )
    assert (
        '<tr id="character-note-1" '
        'class="literary-analysis-character-note" '
        'data-row-detail-for="character-1" hidden>'
    ) in page
    assert re.search(
        r'<span class="character-note-toggle-spacer" aria-hidden="true">'
        r'</span>\s*<a href="character.third.html">Third Character</a>',
        page,
    )
    third_row = re.search(
        r'<tr data-row-group="character-3">(.*?)</tr>',
        page,
        re.DOTALL,
    )
    assert third_row is not None
    third_cells = re.findall(
        r'<td(?:\s[^>]*)?>(.*?)</td>',
        third_row.group(1),
        re.DOTALL,
    )
    assert len(third_cells) == 15
    assert not third_cells[13].strip()
    assert re.search(
        r'<tr data-row-group="character-1" class="character-with-note">'
        r'.*?</tr>\s*'
        r'<tr id="character-note-1" '
        r'class="literary-analysis-character-note" '
        r'data-row-detail-for="character-1" hidden>\s*'
        r'<td colspan="15">\s*<p>A lengthy <strong>bold</strong> note '
        r'&amp; its details\.</p>\s*</td>\s*</tr>',
        page,
        re.DOTALL,
    )

    character_page = (output / 'character.first.html').read_text(
        encoding='utf-8'
    )
    assert '<table id="character-works-table"' in character_page
    assert '<th scope="col">Note</th>' not in character_page
    assert (
        'data-sort-value="Example Work" data-filter-values=\'["Example Work"]\''
    ) in character_page
    assert re.search(
        r'<button class="character-note-toggle".*?'
        r'aria-controls="character-work-note-1".*?'
        r'aria-label="Expand note for Example Work".*?</button>',
        character_page,
        re.DOTALL,
    )
    assert re.search(
        r'<tr id="character-work-note-1" '
        r'class="literary-analysis-character-note" '
        r'data-row-detail-for="character-work-1" hidden>\s*'
        r'<td colspan="3">\s*<p>A lengthy <strong>bold</strong> note '
        r'&amp; its details\.</p>\s*</td>\s*</tr>',
        character_page,
        re.DOTALL,
    )


def test_book_language_is_shown_in_tables_and_detail_metadata(
    tmp_path: Path,
) -> None:
    """Render each book language as an independent filter value."""
    repo_path = tmp_path / 'repo'
    repo_path.mkdir()
    (repo_path / 'library.yml').write_text(
        'relac:\n'
        '  title: Test Library\n'
        '  owner: owner.test\n'
        'owner.test:\n'
        '  name: Test Owner\n'
        'contributor.author:\n'
        '  name: Example Author\n'
        'work.example:\n'
        '  title: Example Work\n'
        '  authors:\n'
        '    - contributor.author\n'
        'work_edition.example.en:\n'
        '  title: Example Work\n'
        '  work: work.example\n'
        '  language: en\n'
        '  edition_type: original\n'
        'work_edition.example.nl:\n'
        '  title: Voorbeeld\n'
        '  work: work.example\n'
        '  language: nl\n'
        '  edition_type: translation\n'
        'book.multi_language:\n'
        '  title: Multi-language book\n'
        '  medium: ebook\n'
        '  format: epub-drm\n'
        '  work_editions:\n'
        '    - work_edition.example.en\n'
        '    - work_edition.example.nl\n',
        encoding='utf-8',
    )
    relac = Relac(YamlRepoLoader(repo_path))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    books_page = (output / 'books.html').read_text(encoding='utf-8')
    assert '<th scope="col">Medium and format</th>' in books_page
    assert (
        '<th scope="col" class="right fit-content">Language</th>' in books_page
    )
    assert (
        '<th scope="col" class="center fit-content" '
        'data-filter-type="number">Works</th>'
    ) in books_page
    assert (
        '<th scope="col" class="right fit-content" '
        'data-filter-type="number" data-filter-unit="percent">'
        'Works read</th>'
    ) in books_page
    medium_format_cell = re.search(
        r'<td data-csv-label="Medium" data-sort-value="ebook" '
        r'data-filter-values=\'([^\']*)\' '
        r'data-filter-groups=\'([^\']*)\'>',
        books_page,
    )
    assert medium_format_cell is not None
    assert json.loads(medium_format_cell.group(1)) == [
        'eBook',
        'ePub (DRM)',
    ]
    assert json.loads(medium_format_cell.group(2)) == {
        'Format': ['ePub (DRM)'],
        'Medium': ['eBook'],
    }
    assert (
        '<span class="table-secondary-text" data-csv-label="Format">'
        'ePub (DRM)</span>'
    ) in books_page
    language_cell = re.search(
        r"""<td class="right fit-content" """
        r"""data-filter-values='([^']*)'>(.*?)</td>""",
        books_page,
    )
    assert language_cell is not None
    assert set(json.loads(language_cell.group(1))) == {'Dutch', 'English'}
    assert set(language_cell.group(2).split(', ')) == {'Dutch', 'English'}

    book_page = (output / 'book.multi_language.html').read_text(
        encoding='utf-8'
    )
    assert '<dt>Medium and format</dt>' in book_page
    assert 'eBook' in book_page
    assert 'ePub (DRM)' in book_page
    language_fact = re.search(
        r'<dt>Language</dt>\s*<dd>\s*(.*?)\s*</dd>',
        book_page,
        re.DOTALL,
    )
    assert language_fact is not None
    assert set(language_fact.group(1).split(', ')) == {'Dutch', 'English'}


def test_work_edition_table_shows_work_details_and_original_language(
    tmp_path: Path,
) -> None:
    """Use the connected work's details and original edition language."""
    repo_path = tmp_path / 'repo'
    repo_path.mkdir()
    (repo_path / 'library.yml').write_text(
        'relac:\n'
        '  title: Test Library\n'
        'work.example:\n'
        '  title: Example Work\n'
        '  authors: []\n'
        '  work_type: literary-fiction\n'
        '  work_structure: novel\n'
        'work_edition.example.original:\n'
        '  title: Example Original\n'
        '  work: work.example\n'
        '  edition_type: original\n'
        '  language: en\n'
        'work_edition.example.translation:\n'
        '  title: Example Translation\n'
        '  work: work.example\n'
        '  edition_type: translation\n'
        '  language: nl\n'
        'work.without_original:\n'
        '  title: Work Without Original Edition\n'
        '  authors: []\n'
        '  work_structure: essay\n'
        'work_edition.without_original:\n'
        '  title: Edition Without Original Edition\n'
        '  work: work.without_original\n',
        encoding='utf-8',
    )
    relac = Relac(YamlRepoLoader(repo_path))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    page = (output / 'work-editions.html').read_text(encoding='utf-8')
    table_match = re.search(
        r'<table id="work-editions-table".*?</table>',
        page,
        re.DOTALL,
    )
    assert table_match is not None
    table = table_match.group()
    assert (
        table.index('>Authors</th>')
        < table.index('>Illustrators</th>')
        < table.index('>Translators</th>')
        < table.index('>Work structure</th>')
    )
    assert '<th scope="col" class="fit-content">Work structure</th>' in table
    assert '<th scope="col" class="fit-content">Work category</th>' in table
    assert '<th scope="col" class="fit-content">Original language</th>' in table
    assert table.index('>Language</th>') < table.index(
        '>Original language</th>'
    )

    rows = {
        row_id: row
        for row_id, row in re.findall(
            r'<tr data-href="(work_edition\.[^"]+)\.html"[^>]*>(.*?)</tr>',
            table,
            re.DOTALL,
        )
    }
    original_row = rows['work_edition.example.original']
    translation_row = rows['work_edition.example.translation']
    missing_original_row = rows['work_edition.without_original']
    assert (
        '<td class="fit-content" data-filter-values=\'["Novel"]\'>Novel</td>'
        in original_row
    )
    assert (
        '<td class="fit-content" '
        'data-filter-values=\'["Literary fiction"]\'>Literary fiction</td>'
        in original_row
    )
    assert (
        '<td class="fit-content" data-filter-values=\'["English"]\'>'
        'English</td>' in original_row
    )
    assert '<td class="right fit-content">Dutch</td>' in translation_row
    assert (
        '<td class="fit-content" data-filter-values=\'["English"]\'>'
        'English</td>' in translation_row
    )
    assert (
        '<td class="fit-content" data-filter-values=\'["Essay"]\'>Essay</td>'
        in missing_original_row
    )
    assert (
        '<td class="fit-content" '
        'data-filter-values=\'["Unspecified"]\'>Unspecified</td>'
        in missing_original_row
    )
    assert '<td class="fit-content" data-filter-values=\'[]\'></td>' in (
        missing_original_row
    )


def test_work_tables_show_finished_reading_session_counts(
    tmp_path: Path,
) -> None:
    """Display finished-session totals on works and work-edition tables."""
    relac = Relac(YamlRepoLoader(Path(__file__).parent / 'simple_project'))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    works_page = (output / 'works.html').read_text(encoding='utf-8')
    work_editions_page = (output / 'work-editions.html').read_text(
        encoding='utf-8'
    )
    work_id = 'work.george_orwell__nineteen_eighty_four'
    edition_id = 'work_edition.george_orwell__nineteen_eighty_four__original'

    works_table = re.search(
        r'<table id="works-table".*?</table>', works_page, re.DOTALL
    )
    work_editions_table = re.search(
        r'<table id="work-editions-table".*?</table>',
        work_editions_page,
        re.DOTALL,
    )
    assert works_table is not None
    assert work_editions_table is not None

    for table in (works_table.group(), work_editions_table.group()):
        assert re.search(
            r'<th scope="col" class="right fit-content" '
            r'data-sort-type="number" data-filter-type="number">'
            r'Times read</th>\s*</tr>',
            table,
        )

    work_row = re.search(
        rf'<tr data-href="{re.escape(work_id)}\.html"[^>]*>(.*?)</tr>',
        works_table.group(),
        re.DOTALL,
    )
    edition_row = re.search(
        rf'<tr data-href="{re.escape(edition_id)}\.html"[^>]*>(.*?)</tr>',
        work_editions_table.group(),
        re.DOTALL,
    )
    assert work_row is not None
    assert edition_row is not None
    count_cell = re.compile(
        r'<td class="right fit-content" data-sort-value="3">\s*'
        r'<pre>3</pre>\s*</td>'
    )
    assert count_cell.search(work_row.group(1))
    assert count_cell.search(edition_row.group(1))


def test_reading_list_separates_edition_and_original_languages(
    tmp_path: Path,
) -> None:
    """Keep edition language distinct from the work's original language."""
    repo_path = tmp_path / 'repo'
    repo_path.mkdir()
    (repo_path / 'library.yml').write_text(
        'relac:\n'
        '  title: Test Library\n'
        'contributor.author:\n'
        '  name: Example Author\n'
        'work.example:\n'
        '  title: Example Work\n'
        '  authors:\n'
        '    - contributor.author\n'
        'work_edition.example.original:\n'
        '  title: Example Work\n'
        '  work: work.example\n'
        '  edition_type: original\n'
        '  language: en\n'
        'work_edition.example.translation:\n'
        '  title: Example Translation\n'
        '  work: work.example\n'
        '  edition_type: translation\n'
        'reading_list.example:\n'
        '  name: Example List\n'
        '  works:\n'
        '    - order: 1\n'
        '      work: work.example\n'
        '    - order: 2\n'
        '      work: work.example\n'
        '      work_edition: work_edition.example.translation\n',
        encoding='utf-8',
    )
    relac = Relac(YamlRepoLoader(repo_path))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    reading_list_page = (output / 'reading_list.example.html').read_text(
        encoding='utf-8'
    )
    table_match = re.search(
        r'<table id="works-table".*?</table>',
        reading_list_page,
        re.DOTALL,
    )
    assert table_match is not None
    table = table_match.group()
    table_header = re.search(r'<thead>(.*?)</thead>', table, re.DOTALL)
    assert table_header is not None
    assert table_header.group(1).count('>Language / edition type</th>') == 1
    assert '>Language</th>' not in table_header.group(1)
    assert '>Original language</th>' in table_header.group(1)

    rows = re.findall(
        r'<tr data-href="work\.example\.html"[^>]*>(.*?)</tr>',
        table,
        re.DOTALL,
    )
    assert len(rows) == 2
    for row in rows:
        language_cell = re.search(
            r'<td class="fit-content" data-csv-label="Language" '
            r'data-filter-values=\'([^\']*)\' '
            r'data-filter-groups=\'([^\']*)\'>(.*?)</td>',
            row,
            re.DOTALL,
        )
        assert language_cell is not None
        has_work_edition = 'href="work_edition.example.translation.html"' in row
        assert json.loads(language_cell.group(1)) == (
            ['Translation'] if has_work_edition else []
        )
        assert json.loads(language_cell.group(2)) == {
            'Edition type': ['Translation'] if has_work_edition else [],
            'Language': [],
        }
        assert 'English' not in language_cell.group(3)

        original_language_cell = re.search(
            r'<td class="fit-content" data-filter-values=\'([^\']*)\'>(.*?)'
            r'</td>',
            row,
            re.DOTALL,
        )
        assert original_language_cell is not None
        assert json.loads(original_language_cell.group(1)) == ['English']
        assert original_language_cell.group(2).strip() == 'English'

    chart_options = re.search(
        r'<select id="reading-list-works-chart-dimension">(.*?)</select>',
        reading_list_page,
        re.DOTALL,
    )
    assert chart_options is not None
    assert '<option value="edition-type">Edition type</option>' in (
        chart_options.group(1)
    )
    assert (
        '<option value="original-language">Original language</option>'
        in chart_options.group(1)
    )
    chart_rows = re.findall(
        r'<tr data-href="work\.example\.html" data-chart-values=\'([^\']+)\'>',
        table,
    )
    assert len(chart_rows) == 2
    chart_values = [json.loads(row) for row in chart_rows]
    assert all(values['language'] == ['Unspecified'] for values in chart_values)
    assert all(
        values['original-language'] == ['English'] for values in chart_values
    )
    assert {tuple(values['edition-type']) for values in chart_values} == {
        ('Unspecified',),
        ('Translation',),
    }


def test_books_without_a_publisher_or_imprint_have_no_value_filter_options(
    tmp_path: Path,
) -> None:
    """Include missing publishers and imprints in their No value options."""
    repo_path = tmp_path / 'repo'
    repo_path.mkdir()
    (repo_path / 'library.yml').write_text(
        'relac:\n'
        '  title: Test Library\n'
        '  owner: owner.test\n'
        'owner.test:\n'
        '  name: Test Owner\n'
        'publisher.sample:\n'
        '  name: Sample Publisher\n'
        'book.unpublished:\n'
        '  title: Unpublished book\n'
        '  medium: ebook\n'
        '  format: epub-drm\n'
        'book.no_imprint:\n'
        '  title: Book without an imprint\n'
        '  publisher: publisher.sample\n'
        '  medium: ebook\n'
        '  format: epub-drm\n',
        encoding='utf-8',
    )

    relac = Relac(YamlRepoLoader(repo_path))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    books_page = (output / 'books.html').read_text(encoding='utf-8')
    publisher_cells = re.findall(
        r'<td data-filter-values=\'([^\']*)\' '
        r'data-filter-groups=\'([^\']*)\'>.*?</td>',
        books_page,
        re.DOTALL,
    )
    assert len(publisher_cells) == 2
    assert json.loads(publisher_cells[0][0]) == []
    assert json.loads(publisher_cells[0][1]) == {
        'Publisher': [''],
        'Imprint': [''],
    }
    assert json.loads(publisher_cells[1][0]) == ['Sample Publisher']
    assert json.loads(publisher_cells[1][1]) == {
        'Publisher': ['Sample Publisher'],
        'Imprint': [''],
    }


def test_generated_analysis_pages_have_read_status_controls(
    tmp_path: Path,
) -> None:
    """Render stable read-status keys on work and chapter analysis pages."""
    repo_path = Path(__file__).parent / 'simple_project'
    relac = Relac(YamlRepoLoader(repo_path))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    analysis_page = (
        output / 'literary_analysis.work.john_williams__stoner.html'
    ).read_text(encoding='utf-8')
    analysis_key = 'work:work.john_williams__stoner:analysis'
    assert f'data-read-page-key="{analysis_key}"' in analysis_page
    assert 'Mark as read' in analysis_page
    assert 'literary-analysis-read-toggle-icon' in analysis_page
    assert 'static/literary-analysis-read-status.js' in analysis_page
    assert 'aria-label="Summary available"' in analysis_page
    assert 'aria-label="Analysis available"' in analysis_page

    chapter_page_path = (
        output / 'literary_analysis_chapter.work.john_williams__stoner.'
        'part-1.chapter-1.html'
    )
    chapter_page = chapter_page_path.read_text(encoding='utf-8')
    chapter_page_id = chapter_page_path.stem.removeprefix(
        'literary_analysis_chapter.work.john_williams__stoner.'
    )
    chapter_key = f'work:work.john_williams__stoner:chapter:{chapter_page_id}'
    assert f'data-read-page-key="{chapter_key}"' in chapter_page
    assert 'Mark as read' in chapter_page
    assert 'literary-analysis-read-toggle-icon' in chapter_page
    assert 'aria-label="Summary available"' in chapter_page
    assert 'aria-label="Analysis available"' in chapter_page
    assert 'data-read-group-label="Chapters"' in chapter_page
    assert 'data-read-group-label="Part 1"' in chapter_page


def test_generated_chapter_pages_render_mermaid_diagrams(
    tmp_path: Path,
) -> None:
    """Include Mermaid code blocks and the renderer on generated pages."""
    relac = Relac(YamlRepoLoader(Path(__file__).parent / 'simple_project'))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    chapter_page = (
        output / 'literary_analysis_chapter.work.john_williams__stoner.'
        'part-1.chapter-1.html'
    ).read_text(encoding='utf-8')

    assert chapter_page.count('class="language-mermaid"') == 2
    assert 'flowchart TD' in chapter_page
    assert 'sequenceDiagram' in chapter_page
    assert 'static/mermaid.js' in chapter_page
    assert (output / 'static' / 'mermaid.js').is_file()


def test_generated_chapter_pages_combine_overlapping_ranges(
    tmp_path: Path,
) -> None:
    """Render chapter-level and range-level content on shared pages."""
    relac = Relac(YamlRepoLoader(Path(__file__).parent / 'simple_project'))
    relac.import_data()
    work = next(
        work
        for work in relac.database.get_all_values(Work)
        if work.id == 'work.john_williams__stoner'
    )
    work.chapters = [
        *[
            ChapterAnalysis(
                number=number,
                part=1,
                summary=f'Summary for chapter {number}.',
            )
            for number in range(1, 18)
        ],
        ChapterAnalysis(
            number=1,
            end_number=17,
            part=1,
            analysis='Analysis for chapters 1-17.',
        ),
        ChapterAnalysis(
            number=18,
            end_number=20,
            part=1,
            summary='Summary for chapters 18-20.',
        ),
        ChapterAnalysis(
            number=18,
            end_number=20,
            part=1,
            analysis='Analysis for chapters 18-20.',
        ),
    ]
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    first_page = output / (
        'literary_analysis_chapter.work.john_williams__stoner.'
        'part-1.chapters-1-17.html'
    )
    first_page_content = first_page.read_text(encoding='utf-8')
    assert 'Part 1: Chapters 1-17' in first_page_content
    assert 'Summary for chapter 1.' in first_page_content
    assert 'Summary for chapter 17.' in first_page_content
    assert 'Analysis for chapters 1-17.' in first_page_content
    assert not (
        output / 'literary_analysis_chapter.work.john_williams__stoner.'
        'part-1.chapter-1.html'
    ).exists()

    matching_range_page = output / (
        'literary_analysis_chapter.work.john_williams__stoner.'
        'part-1.chapters-18-20.html'
    )
    matching_range_content = matching_range_page.read_text(encoding='utf-8')
    assert 'Summary for chapters 18-20.' in matching_range_content
    assert 'Analysis for chapters 18-20.' in matching_range_content


def test_titled_work_parts_display_titles_in_numeric_order(
    tmp_path: Path,
) -> None:
    """Replace visible part numbers with titles without sorting by title."""
    relac = Relac(YamlRepoLoader(Path(__file__).parent / 'simple_project'))
    relac.import_data()
    work = next(
        work
        for work in relac.database.get_all_values(Work)
        if work.id == 'work.john_williams__stoner'
    )
    work.parts = [
        WorkPart(number=10, title='Zeta'),
        WorkPart(number=2, title='Alpha'),
        WorkPart(number=1, title='Middle'),
    ]
    work.chapters = [
        ChapterAnalysis(number=1, part=10, summary='Part ten.'),
        ChapterAnalysis(number=1, part=2, summary='Part two.'),
        ChapterAnalysis(number=1, part=1, summary='Part one.'),
    ]
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    work_page = (output / f'{work.id}.html').read_text(encoding='utf-8')
    part_title_positions = [
        work_page.index(f'>{title}</summary>')
        for title in ('Middle', 'Alpha', 'Zeta')
    ]
    assert part_title_positions == sorted(part_title_positions)
    for part_number in (1, 2, 10):
        assert f'>Part {part_number}</summary>' not in work_page

    chapter_page = (
        output / f'literary_analysis_chapter.{work.id}.part-1.chapter-1.html'
    ).read_text(encoding='utf-8')
    assert 'Middle: Chapter 1' in chapter_page
    assert 'Part 1: Chapter 1' not in chapter_page
    assert 'class="literary-analysis-menu-label">Chapter 1</span>' in (
        chapter_page
    )
    assert 'class="detail-title" id="chapter-title">Middle: Chapter 1</h2>' in (
        chapter_page
    )


def test_generates_reading_challenge_index_and_detail_pages(  # noqa: PLR0915
    tmp_path: Path,
) -> None:
    """Render challenge counts, outcomes, and only matching sessions."""
    relac = Relac(YamlRepoLoader(Path(__file__).parent / 'simple_project'))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    index_page = (output / 'index.html').read_text(encoding='utf-8')
    assert '<div class="content dashboard-content">' in index_page
    assert 'href="contributors.html">contributors</a>' in index_page
    assert 'href="work-editions.html">editions</a>' in index_page
    assert 'href="works.html">works</a>' in index_page
    assert 'href="collections.html">book collections</a>' in index_page
    assert 'href="books.html">books</a>' in index_page
    for href in (
        'contributors.html',
        'work-editions.html',
        'works.html',
        'collections.html',
        'books.html',
    ):
        assert re.search(rf'<a href="{href}">\d+</a>', index_page)
    assert '<h2><a href="reading-sessions.html">Currently reading</a></h2>' in (
        index_page
    )
    assert (
        '<h2><a href="reading-challenges.html">Reading challenges</a></h2>'
        in index_page
    )
    borrowed_table = re.search(
        r'<table id="borrowed-loans-table".*?</table>',
        index_page,
        re.DOTALL,
    )
    assert borrowed_table is None
    assert '2026-09-01' not in index_page
    assert 'No active loans.' in index_page
    assert index_page.index('Books borrowed by') < index_page.index(
        'id="dashboard-reading-list-1"'
    )
    assert (
        '<h3 class="table-card-title"><a href="reading_list.'
        'my_reading_list.html">'
        'My reading list</a></h3>'
    ) in index_page
    dashboard_list = re.search(
        r'<table id="dashboard-reading-list-1".*?</table>',
        index_page,
        re.DOTALL,
    )
    assert dashboard_list is not None
    assert (
        'work.john_williams__butchers_crossing.html' in dashboard_list.group()
    )
    assert 'work.freida_mcfadden__the_witch.html' in dashboard_list.group()
    assert 'work.john_williams__stoner.html' in dashboard_list.group()
    assert (
        'work_edition.stephen_king__mr_harrigans_phone__nl.html'
        in dashboard_list.group()
    )
    assert 'De telefoon van meneer Harrigan' in dashboard_list.group()
    assert (
        '<th scope="col" class="fit-content">Language / edition type</th>'
        in dashboard_list.group()
    )
    assert (
        '<th scope="col" class="fit-content">Language</th>'
        not in dashboard_list.group()
    )
    assert '<th scope="col">Note</th>' in dashboard_list.group()
    reading_list_page = (
        output / 'reading_list.my_reading_list.html'
    ).read_text(encoding='utf-8')
    assert '<dt>Inherited lists</dt>' in reading_list_page
    assert (
        '<a href="reading_list.dutch_translations.html">Dutch translations</a>'
    ) in reading_list_page
    assert '<dt>Prune read items</dt>' in reading_list_page
    assert '<dd>No</dd>' in reading_list_page
    assert re.search(
        r'<a href="work_edition\.john_williams__stoner__original\.html">'
        r'Stoner</a>\s*<span class="table-secondary-text" '
        r'data-csv-label="Work title">'
        r'<a href="work\.john_williams__stoner\.html">Stoner</a></span>',
        reading_list_page,
    )
    assert (
        '<th scope="col" class="fit-content">Language / edition type</th>'
        in reading_list_page
    )
    assert reading_list_page.index('<th scope="col">Series</th>') < (
        reading_list_page.index(
            '<th scope="col" class="fit-content">Language / edition type</th>'
        )
    )
    assert '<th scope="col" class="center fit-content">Editions</th>' not in (
        reading_list_page
    )
    assert '<th scope="col">Note</th>' in reading_list_page
    assert reading_list_page.index(
        '<th scope="col" class="right fit-content">Availability</th>'
    ) < reading_list_page.index('<th scope="col">Note</th>')
    assert re.search(
        r'<tr data-href="work\.john_williams__stoner\.html"[^>]*>'
        r'.*?<td>Try the original edition first\.</td>\s*'
        r'<td class="right fit-content" data-sort-value="1">\s*'
        r'<pre>1</pre>\s*</td>\s*</tr>',
        reading_list_page,
        re.DOTALL,
    )
    assert re.search(
        r'<td class="fit-content" data-csv-label="Language" '
        r'data-filter-values=\'\["English", "Or'
        r'iginal"\]\' '
        r'data-filter-groups=\'\{"Edition type": \["Original"\], '
        r'"Language": \["English"\]\}\'>\s*English\s*'
        r'<span class="table-secondary-text" '
        r'data-csv-label="Edition type">Original</span>\s*</td>',
        reading_list_page,
    )
    assert (
        len(
            re.findall(
                r'<tr data-href="work\.john_williams__stoner\.html"[^>]*>',
                reading_list_page,
            )
        )
        == 1
    )
    assert re.search(
        r'<tr data-href="work\.stephen_king__mr_harrigans_phone\.html"[^>]*>'
        r'.*?<pre>5</pre>',
        reading_list_page,
        re.DOTALL,
    )
    assert (
        'href="work_edition.stephen_king__mr_harrigans_phone__nl.html">'
        'De telefoon van meneer Harrigan</a>'
    ) in reading_list_page
    lists_page = (output / 'lists.html').read_text(encoding='utf-8')
    assert re.search(
        r'<tr data-href="reading_list\.my_reading_list\.html"[^>]*>'
        r'.*?<pre>\s*6\s*</pre>',
        lists_page,
        re.DOTALL,
    )
    assert (
        'data-filter-groups=\'{"Work": ["Stoner"], '
        '"Work Edition": ["Stoner"]}\''
    ) in reading_list_page
    butchers_crossing_row = re.search(
        r'<tr data-href="work\.john_williams__butchers_crossing\.html"[^>]*>'
        r'(.*?)</tr>',
        reading_list_page,
        re.DOTALL,
    )
    assert butchers_crossing_row is not None
    assert 'work_edition' not in butchers_crossing_row.group(1)
    assert 'data-filter-groups=' in butchers_crossing_row.group(1)
    assert '"Work": ["Butcher' in butchers_crossing_row.group(1)
    assert '"Work Edition": []' in butchers_crossing_row.group(1)
    assert (
        re.search(
            r'<td class="fit-content" data-csv-label="Language" '
            r'data-filter-values=\'\[\]\' '
            r'data-filter-groups=\'\{"Edition '
            r'type": \[\], "Language": \[\]\}\'>'
            r'\s*</td>',
            butchers_crossing_row.group(1),
        )
        is not None
    )
    assert re.search(
        r'<td>\s*</td>\s*'
        r'<td class="right fit-content" data-sort-value="0">\s*'
        r'<pre>0</pre>\s*</td>\s*$',
        butchers_crossing_row.group(1),
    )
    assert 'class="reading-challenge-list"' in index_page
    assert (
        'class="reading-challenge-status reading-challenge-status--in-progress"'
        in index_page
    )
    assert '2 of 2 sessions' in index_page
    assert re.search(r'<pre>100\.0%</pre>\s*2 of 2 sessions', index_page)
    assert re.search(
        r'<div class="reading-challenge-meter" role="progressbar" '
        r'aria-label="Finish 2 sessions in 2026 progress" aria-valuemin="0" '
        r'aria-valuemax="2" aria-valuenow="2">\s*'
        r'<span class="reading-challenge-meter-fill" '
        r'style="width: 100(?:\.0)?%;"></span>\s*</div>',
        index_page,
    )
    assert 'Finish 3 sessions in 2026' in index_page
    assert 'Closed challenge: finish 3 sessions in 2026' not in index_page
    assert re.search(
        r'<a class="reading-challenge-entry" '
        r'href="reading_challenge\.challenge_2026\.html">.*?'
        r'class="reading-challenge-progress".*?</a>',
        index_page,
        re.DOTALL,
    )

    challenges_page = (output / 'reading-challenges.html').read_text(
        encoding='utf-8'
    )
    assert '<a href="reading-sessions.html">Reading sessions</a>' in (
        challenges_page
    )
    assert '<span aria-current="page">Reading challenges</span>' in (
        challenges_page
    )
    assert 'Finish 2 sessions in 2026' in challenges_page
    assert (
        '<a href="reading-sessions.html" class="active">Reading sessions</a>'
    ) in challenges_page
    assert (
        '<a href="reading-challenges.html" class="active" '
        'aria-current="page">Reading challenges</a>'
    ) in challenges_page
    assert re.search(r'<pre>2</pre>\s*/\s*<pre>2</pre>', challenges_page)
    assert re.search(r'<pre>2</pre>\s*/\s*<pre>3</pre>', challenges_page)
    assert 'Reached' in challenges_page
    assert 'In progress' in challenges_page
    assert 'Not reached' in challenges_page
    assert 'reading-challenge-result--reached' in challenges_page
    assert 'reading-challenge-result--in-progress' in challenges_page
    assert 'reading-challenge-result--not-reached' in challenges_page
    assert 'reading-challenge-state--in-progress' in challenges_page
    assert 'reading-challenge-state--closed' in challenges_page
    assert 'href="reading_challenge.challenge_2026.html"' in challenges_page
    assert 'Finish 3 sessions in 2026' in challenges_page
    assert 'Closed challenge: finish 3 sessions in 2026' in challenges_page

    chart_pages = {
        'contributors.html': (
            'contributors-table',
            'contributors-chart',
            (
                'state',
                'countries',
                'age',
                'works',
                'reading-state',
                'works-read',
                'rating',
            ),
        ),
        'works.html': (
            'works-table',
            'works-chart',
            (
                'authors',
                'structure',
                'category',
                'primary-genre',
                'series',
                'language',
                'rating',
                'reading-state',
                'availability',
            ),
        ),
        'work-editions.html': (
            'work-editions-table',
            'work-editions-chart',
            (
                'work',
                'authors',
                'illustrators',
                'translators',
                'type',
                'language',
                'rating',
                'reading-state',
                'availability',
            ),
        ),
        'books.html': (
            'books-table',
            'books-chart',
            (
                'contributors',
                'illustrators',
                'translators',
                'publisher',
                'imprint',
                'medium',
                'format',
                'language',
                'works',
                'availability',
                'owned',
                'reading-state',
                'works-read',
                'rating',
            ),
        ),
        'lists.html': (
            'lists-table',
            'lists-chart',
            ('works', 'availability', 'reading-state', 'works-read', 'rating'),
        ),
        'series.html': (
            'series-table',
            'series-chart',
            ('works', 'availability', 'reading-state', 'works-read', 'rating'),
        ),
        'characters.html': (
            'characters-table',
            'characters-chart',
            ('country', 'works'),
        ),
        'locations.html': (
            'literary-analysis-locations-table',
            'locations-chart',
            ('country', 'works'),
        ),
        'collections.html': (
            'collections-table',
            'collections-chart',
            ('books', 'owned', 'rating'),
        ),
        'owners.html': (
            'owners-table',
            'owners-chart',
            ('type', 'availability', 'books'),
        ),
        'labels.html': (
            'labels-table',
            'labels-chart',
            (
                'resource-types',
                'contributors',
                'works',
                'work-editions',
                'series',
                'reading-lists',
                'reading-sessions',
                'books',
                'owners',
                'collections',
                'resources',
            ),
        ),
        'reading-challenges.html': (
            'reading-challenges-table',
            'reading-challenges-chart',
            ('sessions', 'state', 'status'),
        ),
    }
    chart_comparisons = {
        'contributors.html': {'works': 'Works per contributor'},
        'books.html': {'works': 'Work editions per book'},
        'lists.html': {'works': 'Works per list'},
        'series.html': {'works': 'Works per series'},
        'characters.html': {'works': 'Works per character'},
        'locations.html': {'works': 'Works per location'},
        'collections.html': {'books': 'Books per collection'},
        'owners.html': {'books': 'Books per owner'},
        'labels.html': {
            'contributors': 'Contributors per label',
            'works': 'Works per label',
            'work-editions': 'Work editions per label',
            'series': 'Series per label',
            'reading-lists': 'Reading lists per label',
            'reading-sessions': 'Reading sessions per label',
            'books': 'Books per label',
            'owners': 'Owners per label',
            'collections': 'Collections per label',
            'resources': 'Resources per label',
        },
        'reading-challenges.html': {'sessions': 'Sessions per challenge'},
    }
    for page_name, (table_id, chart_id, dimensions) in chart_pages.items():
        page = (output / page_name).read_text(encoding='utf-8')
        chart_panel = re.search(
            r'<details class="card entity-distribution-chart-card"[^>]*>',
            page,
        )
        assert chart_panel is not None
        assert ' open' not in chart_panel.group()
        assert f'id="{chart_id}"' in page
        assert f'data-distribution-table="{table_id}"' in page
        assert f'id="{chart_id}-clear-filter"' in page
        assert 'static/entity-distribution-chart.js' in page
        canvas_match = re.search(rf'<canvas id="{chart_id}"[^>]*>', page)
        assert canvas_match is not None
        comparison_match = re.search(
            r"data-chart-comparison-dimensions='([^']*)'",
            canvas_match.group(),
        )
        assert comparison_match is not None
        comparisons = chart_comparisons.get(page_name, {})
        assert json.loads(comparison_match.group(1)) == comparisons
        for dimension, label in comparisons.items():
            assert re.search(
                rf'<option value="{dimension}"(?: [^>]*)?>'
                rf'{re.escape(label)}</option>',
                page,
            )
        for chart_type in ('bar', 'pie'):
            assert f'<option value="{chart_type}"' in page
        for dimension in dimensions:
            assert f'<option value="{dimension}"' in page

        table_match = re.search(
            rf'<table id="{table_id}".*?</table>', page, re.DOTALL
        )
        assert table_match is not None
        table = table_match.group()
        table_header = re.search(r'<thead>(.*?)</thead>', table, re.DOTALL)
        assert table_header is not None
        row_matches = re.findall(
            r'<tr data-href=\"[^\"]+\"[^>]*data-chart-va'
            r"lues='([^']+)'[^>]*>(.*?)</tr>",
            table,
            re.DOTALL,
        )
        assert row_matches
        column_count = table_header.group(1).count('<th ')
        assert all(row.count('<td') == column_count for _, row in row_matches)
        assert all(
            set(dimensions).issubset(json.loads(values))
            for values, _ in row_matches
        )
        if page_name == 'works.html':
            assert (
                '<th scope="col" class="fit-content">Language</th>'
                in table_header.group(1)
            )
            stoner_row = next(
                (values, row)
                for values, row in row_matches
                if 'href="work.john_williams__stoner.html"' in row
            )
            assert json.loads(stoner_row[0])['language'] == ['English']
            assert (
                '<td class="fit-content" data-filter-values=\'["English"]\'>'
                'English</td>'
            ) in stoner_row[1]
        if page_name == 'books.html':
            assert table.count('data-chart-qualifier=') == len(row_matches)

    sessions_page = (output / 'reading-sessions.html').read_text(
        encoding='utf-8'
    )
    sessions_chart_panel = re.search(
        r'<details class="card reading-sessions-chart-card"[^>]*>',
        sessions_page,
    )
    assert sessions_chart_panel is not None
    assert ' open' not in sessions_chart_panel.group()
    sessions_header = re.search(
        r'<thead>(.*?)</thead>', sessions_page, re.DOTALL
    )
    assert sessions_header is not None
    session_rows = re.findall(
        r'<tr data-href="[^"]+"[^>]*>(.*?)</tr>', sessions_page, re.DOTALL
    )
    assert session_rows
    session_chart_values = re.findall(
        r"data-chart-values='([^']+)'", sessions_page
    )
    assert len(session_chart_values) == len(session_rows)
    column_count = sessions_header.group(1).count('<th ')
    assert all(row.count('<td') == column_count for row in session_rows)
    assert (
        '<a href="reading-sessions.html" class="active" '
        'aria-current="page">Reading sessions</a>'
    ) in sessions_page
    assert re.search(
        r'<a href="reading-challenges\.html"\s*>Reading challenges</a>',
        sessions_page,
    )
    assert '<select id="reading-sessions-chart-period">' in sessions_page
    for period in ('day', 'week', 'month', 'year'):
        assert f'<option value="{period}"' in sessions_page
    assert '<option value="month" selected>Month</option>' in sessions_page
    assert '<select id="reading-sessions-chart-type">' in sessions_page
    assert '<option value="line" selected>Line</option>' in sessions_page
    assert '<option value="bar">Bar</option>' in sessions_page
    assert '<option value="pie">Pie</option>' in sessions_page
    assert (
        'class="entity-distribution-chart-clear-filter" '
        'id="reading-sessions-chart-clear-filter" type="button" hidden>'
        'Clear chart filter' in sessions_page
    )
    assert '<select id="reading-sessions-chart-breakdown">' in sessions_page
    for breakdown in (
        'period',
        'work-edition',
        'primary-genre',
        'series',
        'book',
        'medium',
        'format',
        'work-structure',
        'work-category',
        'language',
        'edition-type',
        'authors',
        'reading-days',
        'work-rating',
        'book-rating',
    ):
        assert f'<option value="{breakdown}"' in sessions_page
    serialized_breakdowns = re.findall(
        r"data-chart-breakdowns='([^']+)'", sessions_page
    )
    assert serialized_breakdowns
    breakdown_data = [json.loads(item) for item in serialized_breakdowns]
    assert [json.loads(item) for item in session_chart_values] == breakdown_data
    assert all('medium' in item and 'format' in item for item in breakdown_data)
    assert any(
        'Literary fiction' in item['work-category'] for item in breakdown_data
    )
    assert (
        '<input id="reading-sessions-chart-cumulative" type="checkbox" checked>'
        in sessions_page
    )
    assert (
        '<th scope="col" data-sort-type="date" data-filter-type="date" '
        'data-sort-empty="first">Start date</th>'
    ) in sessions_page
    assert (
        '<th scope="col" class="fit-content">Language / edition type</th>'
        in (sessions_page)
    )
    assert '<th scope="col">Medium and format</th>' in sessions_page
    assert sessions_page.index('<th scope="col">Work edition</th>') < (
        sessions_page.index('<th scope="col">Authors</th>')
    )
    assert sessions_page.index('<th scope="col">Authors</th>') < (
        sessions_page.index(
            '<th scope="col" class="fit-content">Primary genre</th>'
        )
    )
    assert '<th scope="col" class="fit-content">Work structure</th>' in (
        sessions_page
    )
    assert '<th scope="col" class="fit-content">Work category</th>' in (
        sessions_page
    )
    assert '<th scope="col" class="fit-content">Primary genre</th>' in (
        sessions_page
    )
    assert '<th scope="col">Series</th>' in sessions_page
    assert sessions_page.index('<th scope="col">Book</th>') < (
        sessions_page.index(
            '<th scope="col" class="fit-content">Work structure</th>'
        )
    )
    assert sessions_page.index(
        '<th scope="col" class="fit-content">Work structure</th>'
    ) < sessions_page.index(
        '<th scope="col" class="fit-content">Work category</th>'
    )
    assert sessions_page.index(
        '<th scope="col" class="fit-content">Work category</th>'
    ) < sessions_page.index(
        '<th scope="col" class="fit-content">Language / edition type</th>'
    )
    assert re.search(
        r'<td class="fit-content" data-csv-label="Language" '
        r'data-filter-values=\'\["English", "Original"\]'
        r'\' data-filter-groups=\'\{"Edition type": \["Original"\], '
        r'"Language": \["English"\]\}\'>\s*English\s*'
        r'<span class="table-secondary-text" '
        r'data-csv-label="Edition type">Original</span>\s*</td>',
        sessions_page,
    )
    assert (
        '<td class="fit-content" data-filter-values=\'["Novel"]\'>Novel</td>'
        in (sessions_page)
    )
    stoner_session_row = re.search(
        r'<tr data-href="reading_session\.stoner_finished_2026\.html"[^>]*>'
        r'(.*?)</tr>',
        sessions_page,
        re.DOTALL,
    )
    assert stoner_session_row is not None
    stoner_row = stoner_session_row.group(1)
    assert stoner_row.index(
        'book.john_williams__stoner__vintage_classic_red_spine.html'
    ) < (
        stoner_row.index(
            '<td class="fit-content" data-filter-values=\'["Novel"]\'>'
        )
    )
    assert stoner_row.index(
        '<td class="fit-content" data-filter-values=\'["Novel"]\'>'
    ) < (
        stoner_row.rindex(
            '<td class="fit-content"'
            ' data-filter-values=\'["Literary fiction"]\'>'
        )
    )
    assert stoner_row.rindex(
        '<td class="fit-content" data-filter-values=\'["Literary fiction"]\'>'
    ) < stoner_row.index(
        '<td class="fit-content" data-csv-label="Language" '
        'data-filter-values=\'["English", "Original"]\''
    )
    assert (
        stoner_row.count(
            '<td class="fit-content"'
            ' data-filter-values=\'["Literary fiction"]\'>'
            'Literary fiction</td>'
        )
        == 2
    )
    assert re.search(
        r"<td data-filter-values='\[\]'>\s*</td>",
        stoner_row,
    )
    assert (
        '<td class="fit-content" data-filter-values=\'["Literary fiction"]\'>'
        'Literary fiction</td>'
    ) in sessions_page

    challenge_page = (
        output / 'reading_challenge.challenge_2026.html'
    ).read_text(encoding='utf-8')
    assert '<a href="reading-sessions.html">Reading sessions</a>' in (
        challenge_page
    )
    assert '<a href="reading-challenges.html">Reading challenges</a>' in (
        challenge_page
    )
    assert re.search(
        r'<pre>2</pre>\s*/\s*<pre>2</pre>\s*\(\s*<pre>100%</pre>\s*\)',
        challenge_page,
    )
    assert (
        'class="availability-badge reading-challenge-result '
        'reading-challenge-result--reached">Reached</span>'
    ) in challenge_page
    assert (
        'class="availability-badge reading-challenge-state '
        'reading-challenge-state--in-progress">In progress</span>'
    ) in challenge_page
    assert re.search(
        r'<dt>Finished</dt>\s*<dd>\s*'
        r'<time datetime="2026-10-01" data-local-date>2026-10-01</time>',
        challenge_page,
    )
    assert 'static/reading-sessions-chart.js' in challenge_page
    assert 'static/entity-distribution-chart.js' not in challenge_page
    assert 'id="challenge-reading-sessions-chart"' in challenge_page
    assert (
        'class="entity-distribution-chart-clear-filter" '
        'id="challenge-reading-sessions-chart-clear-filter" type="button" '
        'hidden>Clear chart filter' in challenge_page
    )
    assert (
        'data-reading-sessions-table="challenge-reading-sessions-table"'
        in challenge_page
    )
    assert 'data-chart-values=' in challenge_page
    assert '<select id="challenge-reading-sessions-chart-period">' in (
        challenge_page
    )
    assert (
        challenge_page.index('</dl>')
        < challenge_page.index(
            '<details class="card reading-sessions-chart-card"'
        )
        < challenge_page.index(
            '<table class="resources" data-sortable '
            'id="challenge-reading-sessions-table">'
        )
    )
    assert 'Reading sessions in this challenge' in challenge_page
    assert (
        'data-href="reading_session.nineteen_eighty_four_no_end_date__finished.html"'
        in challenge_page
    )
    assert (
        'data-href="reading_session.stoner_finished_2026.html"'
        in challenge_page
    )
    assert (
        'reading_session.nineteen_eighty_four_finished_2025.html'
        not in challenge_page
    )
    assert 'reading_session.nineteen_eighty_four.html' not in challenge_page

    in_progress_challenge_page = (
        output / 'reading_challenge.challenge_2026_in_progress.html'
    ).read_text(encoding='utf-8')
    assert re.search(
        r'<dt>Estimated finish</dt>\s*<dd>\s*'
        r'<time datetime="2026-10-12" data-local-date>2026-10-12</time>',
        in_progress_challenge_page,
    )

    closed_challenge_page = (
        output / 'reading_challenge.challenge_2026_closed.html'
    ).read_text(encoding='utf-8')
    assert 'Not calculated' in closed_challenge_page
    assert re.search(
        r'<pre>2</pre>\s*/\s*<pre>3</pre>\s*\(\s*<pre>67%</pre>\s*\)',
        closed_challenge_page,
    )
    assert (
        'class="availability-badge reading-challenge-result '
        'reading-challenge-result--not-reached">Not reached</span>'
    ) in closed_challenge_page
    assert (
        'class="availability-badge reading-challenge-state '
        'reading-challenge-state--closed">Closed</span>'
    ) in closed_challenge_page


def test_language_edition_filter_example_has_distinct_combinations(
    tmp_path: Path,
) -> None:
    """Provide original and translated editions for filter examples."""
    relac = Relac(YamlRepoLoader(Path(__file__).parent / 'simple_project'))
    relac.import_data()
    output = tmp_path / 'output'
    relac.create_static_webpage('relac_theme_default', output)

    filter_example_page = (
        output / 'reading_list.language_edition_filter_example.html'
    ).read_text(encoding='utf-8')
    lists_page = (output / 'lists.html').read_text(encoding='utf-8')
    assert re.search(
        r'<tr data-href="reading_list\.language_edition_filter_example'
        r'\.html"[^>]*>'
        r'\s*<td>Language and edition type filter example</td>',
        lists_page,
    )

    rows = re.findall(
        r'<tr data-href="[^"]+"[^>]*>(.*?)</tr>',
        filter_example_page,
        re.DOTALL,
    )
    assert len(rows) == 3

    combinations = set()
    for row in rows:
        group_data = next(
            value
            for value in re.findall(
                r"data-filter-groups='([^']+)'",
                row,
            )
            if '"Language"' in value
        )
        groups = json.loads(group_data)
        combinations.add((groups['Language'][0], groups['Edition type'][0]))

    assert combinations == {
        ('English', 'Original'),
        ('English', 'Translation'),
        ('Spanish', 'Original'),
    }
