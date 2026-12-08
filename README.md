# Relac

## Character names

Characters have a required `first_name` and optional `middle_names`,
`patronymic`, `surname_prefix`, `last_name`, `maiden_name`, `titles`, and
`nicknames`. Titles and nicknames are lists; the other name fields are strings.

```yaml
character.anna:
  first_name: Anna
  patronymic: Ivanovna
  last_name: Smirnova
  maiden_name: Petrova
  nicknames: [Anya]
```

The display name combines titles and name components. Formal address uses
the first name and patronymic when present, otherwise the first title and
surname, including its prefix. Character tables sort by last name (or first
name for a mononym).

Existing `name` values remain supported: the first word is treated as
`first_name` and the remainder as `last_name`, without guessing middle names,
titles, or surname prefixes.

Works can include a `character_note`, displayed on the work's Characters page.
It is separate from notes on individual work-character entries. The old
`narrator.notes` field is still accepted and migrated to `character_note`;
specifying different values for both fields is an error.

```yaml
work.example:
  title: Example Work
  authors: []
  character_note: "The story's characters reflect its central theme."
  narrator:
    perspective: third-person-limited
    character: character.example
    reliable: true
```

## Book ownership

Books can keep the existing list of owner IDs:

```yaml
owners:
  - owner.daryl
```

For ownership details, use an object with an `owner` ID. The optional `since`
date, `note`, `loans` history, and one optional `link` can be recorded for each
owner. The note is displayed in the book's ownership table and the owner's
books table.
Each loan records the borrower, loan date, due date, and optional return date.
Loans without a `returned_on` date are treated as active.
Active loan recipients contribute to the book's availability, while the
existing availability aggregation still gives precedence to a better status.

```yaml
owners:
  - owner: owner.daryl
    since: 2024-05-01
    note: Pages 6-7 are missing.
    loans:
      - loaned_to: owner.library
        loaned_on: 2026-01-02
        due_date: 2026-01-30
        returned_on: 2026-01-29
      - loaned_to: owner.example
        loaned_on: 2026-03-01
        due_date: 2026-03-15
    link:
      title: Loan record
      url: https://example.com/loan
```

The simple ID form remains supported and is treated as an ownership entry
without additional details. `loaned_to` is an owner ID and resolves to its
owner object when the database is resolved. For backwards compatibility, the
former `loaned_to`, `loaned_on`, and `due_date` fields are read as one active
loan.

To show active loans borrowed by additional owners on the homepage, list their
owner IDs in `dashboard_extra_loan_lists` in the `relac` configuration. Each
configured owner gets the same borrowed-loans table as the configured library
owner.

```yaml
relac:
  title: My library
  owner: owner.daryl
  dashboard_extra_loan_lists:
    - owner.example_borrower
```

## Book locations

Book locations are reusable resources that can be shared by multiple
ownership entries. Set an ownership entry's optional `location` to a
`book_location` ID. The location type determines which value field is
required: `address` for a physical location, `path` for an ebook or
audiobook, and `url` for a web location.

```yaml
book_location.home_bookshelf:
  name: Home bookshelf
  location_type: physical
  address: Living room, second shelf

book_location.ebook_library:
  name: Ebook library
  location_type: ebook
  path: ~/Books/ebooks

book_location.audiobook_library:
  name: Audiobook library
  location_type: audiobook
  path: ~/Books/audiobooks

book_location.read_online:
  name: Read online
  location_type: web
  url: https://example.com/library

book.stoner:
  title: Stoner
  owners:
    - owner: owner.daryl
      location: book_location.home_bookshelf
```

The Books section includes a Book locations subpage. Each location page lists
all books linked to it through an ownership entry.

## Chapter summaries and analysis

Chapter entries can still contain a summary and analysis for one chapter.
To cover several consecutive chapters, add `end_number`; it is inclusive.
If the work is divided into parts, set `part` on each entry in the range.
You can define part titles on the work; chapter entries continue to refer to
the part by its number. Parts and their chapter pages are ordered numerically,
and a defined title replaces the visible "Part N" label.

```yaml
parts:
  - number: 1
    title: "The Early Years"

chapters:
  - number: 1
    part: 1
    summary: "Summary for chapter 1."
  - number: 2
    part: 1
    summary: "Summary for chapter 2."
  - number: 1
    end_number: 17
    part: 1
    analysis: "[file:anna_karenina_chapters_1-17_analysis.md]"
```

Entries whose chapter ranges overlap are combined onto one webpage. In the
example above, the page for Part 1, chapters 1-17 contains the two summaries
and the analysis. You can also put a range summary and range analysis in
separate entries; they will appear together when their ranges match or
overlap:

```yaml
chapters:
  - number: 1
    end_number: 17
    part: 1
    summary: "[file:anna_karenina_chapters_1-17_summary.md]"
  - number: 1
    end_number: 17
    part: 1
    analysis: "[file:anna_karenina_chapters_1-17_analysis.md]"
```

Non-overlapping ranges and individual chapters remain separate pages. Existing
chapter entries without `end_number` continue to work as before.

## Mermaid diagrams

Markdown content can include Mermaid diagrams in fenced code blocks. Use the
`mermaid` language name after the opening fence:

````markdown
```mermaid
flowchart TD
    A[Start] --> B[Finish]
```
````

The default theme renders these blocks as diagrams; other fenced code blocks
remain code. Mermaid is loaded from a version-pinned CDN only on pages that
contain a Mermaid block, so those pages need an internet connection to display
diagrams.

The Mermaid version is pinned in the CDN import URL in
`src/relac_theme_default/static/mermaid.js`. To update it, replace the current
`11.17.2` version in that URL with the exact version you want to use. Keep the
version pinned rather than using `@latest`, then regenerate the sample site
and check that its Mermaid diagrams render.

## Locations and coordinates

Locations can include decimal-degree coordinates. Specify both `latitude` and
`longitude`; latitude must be between -90 and 90, and longitude between -180
and 180. Locations without coordinates remain valid.

```yaml
location.university_missouri:
  name: University of Missouri
  country: US
  latitude: 38.9404
  longitude: -92.3277
```

The locations page for a work shows a map with only that work's locations that
have coordinates. The map uses OpenStreetMap tiles and needs an internet
connection to display the map imagery.

## Label colors

Labels can set an optional CSS hex color. The color appears on label pills on
resource pages; labels without a color keep the theme's default appearance.
CSS hex colors with 3, 4, 6, or 8 digits are accepted.

```yaml
label.favorites:
  name: Favorites
  color: "#e76f51"
```
