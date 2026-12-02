(() => {
    document.querySelectorAll("tr[data-href]").forEach((row) => {
        row.addEventListener("click", (event) => {
            const target = event.target;

            if (!(target instanceof Element)) {
                return;
            }

            const cell = target.closest("[data-cell-href]");
            if (cell && row.contains(cell)) {
                window.location.assign(cell.dataset.cellHref);
                return;
            }

            if (target.closest("a, button, input, select, textarea, summary, [contenteditable='true']")) {
                return;
            }

            window.location.assign(row.dataset.href);
        });

        row.addEventListener("keydown", (event) => {
            const target = event.target;

            if (event.key === "Enter" && target instanceof Element && target.matches("[data-cell-href]")) {
                window.location.assign(target.dataset.cellHref);
            }
        });
    });

    const collator = new Intl.Collator(undefined, {
        numeric: true,
        sensitivity: "base"
    });
    const pageUrl = new URL(window.location.href);

    const dateFilterLabelFormatter = new Intl.DateTimeFormat(undefined, {
        dateStyle: "medium",
        timeZone: "UTC"
    });
    const dateFilterMonthYearFormatter = new Intl.DateTimeFormat(undefined, {
        month: "long",
        year: "numeric",
        timeZone: "UTC"
    });
    const dateFilterSearchFormatters = [
        ...["short", "medium", "long", "full"].map((dateStyle) => {
            return new Intl.DateTimeFormat(undefined, { dateStyle, timeZone: "UTC" });
        }),
        ...["numeric", "short", "long"].map((month) => {
            return new Intl.DateTimeFormat(undefined, {
                month,
                year: "numeric",
                timeZone: "UTC"
            });
        })
    ];

    const getDateFilterDate = (value) => {
        const date = new Date(`${value}T00:00:00Z`);
        return Number.isNaN(date.valueOf()) ? null : date;
    };

    const getDateFilterGroups = (cell) => {
        const value = (cell?.dataset.sortValue ?? "").trim();
        if (!getDateFilterDate(value)) {
            return { "": getFilterValues(cell) };
        }

        return {
            Years: [`year:${value.slice(0, 4)}`],
            Months: [`month:${value.slice(0, 7)}`],
            Dates: [`date:${value}`]
        };
    };

    const getDateFilterOptionLabel = (value) => {
        const [precision, dateValue] = value.split(":", 2);
        if (precision === "year") {
            return dateValue;
        }

        const date = getDateFilterDate(
            precision === "month" ? `${dateValue}-01` : dateValue
        );
        if (!date) {
            return value || "No value";
        }

        return precision === "month"
            ? dateFilterMonthYearFormatter.format(date)
            : dateFilterLabelFormatter.format(date);
    };

    const matchesDateFilter = (value, query) => {
        const normalizedQuery = query.toLocaleLowerCase();
        const [precision, dateValue] = value.split(":", 2);

        if (precision === "year") {
            return dateValue.toLocaleLowerCase().includes(normalizedQuery);
        }

        const date = getDateFilterDate(
            precision === "month" ? `${dateValue}-01` : dateValue
        );

        if (!date) {
            return value.toLocaleLowerCase().includes(normalizedQuery);
        }

        const yearMonth = dateValue.slice(0, 7);
        const yearMonthQuery = normalizedQuery.match(/^(\d{4})[-/.](\d{1,2})$/);
        if (yearMonthQuery && yearMonth === `${yearMonthQuery[1]}-${yearMonthQuery[2].padStart(2, "0")}`) {
            return true;
        }

        const monthYearQuery = normalizedQuery.match(/^(\d{1,2})[-/.](\d{4})$/);
        if (monthYearQuery && yearMonth === `${monthYearQuery[2]}-${monthYearQuery[1].padStart(2, "0")}`) {
            return true;
        }

        return [
            dateValue,
            dateValue.slice(0, 7),
            dateValue.slice(0, 4),
            ...dateFilterSearchFormatters.map((formatter) => formatter.format(date))
        ].some((formattedValue) => formattedValue.toLocaleLowerCase().includes(normalizedQuery));
    };

    const updateQueryValues = (key, values) => {
        pageUrl.searchParams.delete(key);
        values.forEach((value) => pageUrl.searchParams.append(key, value));
        window.history.replaceState(
            window.history.state,
            "",
            `${pageUrl.pathname}${pageUrl.search}${pageUrl.hash}`
        );
    };

    const getCellValue = (cell) => {
        if (!cell) {
            return "";
        }

        return (cell.dataset.sortValue ?? cell.textContent ?? "").trim();
    };

    const getFilterValues = (cell) => {
        if (!cell) {
            return [""];
        }

        if (cell.dataset.filterValues !== undefined) {
            const values = JSON.parse(cell.dataset.filterValues);
            return values.length > 0 ? values : [""];
        }

        return [(cell.textContent ?? "").trim()];
    };

    const getFilterGroups = (cell) => {
        if (!cell || cell.dataset.filterGroups === undefined) {
            return { "": getFilterValues(cell) };
        }

        const groups = JSON.parse(cell.dataset.filterGroups);
        if (!groups || typeof groups !== "object" || Array.isArray(groups)) {
            return {};
        }

        return Object.fromEntries(Object.entries(groups).map(([label, values]) => {
            return [
                label,
                Array.isArray(values) && values.length === 0 ? [""] : values
            ];
        }));
    };

    const getFilterSelectionKey = (groupLabel, value) => {
        return JSON.stringify([groupLabel, value]);
    };

    const getColumnFilterValues = (cell, isDateFilter) => {
        if (!isDateFilter) {
            return getFilterValues(cell);
        }

        return Object.values(getDateFilterGroups(cell)).flat();
    };

    const isNumeric = (value) => {
        return value !== "" && Number.isFinite(Number(value.replace(/,/g, "")));
    };

    const parseFilterNumber = (value) => {
        const normalizedValue = String(value).trim().replace(/,/g, "").replace(/%$/, "");
        if (!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$/.test(normalizedValue)) {
            return null;
        }

        const number = Number(normalizedValue);
        return Number.isFinite(number) ? number : null;
    };

    const getFilterType = (header) => {
        if (header.dataset.filterType === "date") {
            return "date";
        }

        if (
            header.dataset.filterType === "number" ||
            header.dataset.sortType === "number"
        ) {
            return "number";
        }

        return "text";
    };

    const getCellTextFilterValues = (cell) => {
        return Object.values(getFilterGroups(cell))
            .filter(Array.isArray)
            .flat()
            .map(String);
    };

    const getCellNumberFilterValues = (cell) => {
        if (!cell) {
            return [];
        }

        const countValues = Array.from(cell.querySelectorAll(".availability-count"))
            .map((count) => parseFilterNumber(count.textContent ?? ""))
            .filter((value) => value !== null);
        if (countValues.length > 0) {
            return countValues;
        }

        const sortValue = cell.dataset.sortValue;
        if (sortValue !== undefined) {
            const value = parseFilterNumber(sortValue);
            return value === null ? [] : [value];
        }

        const value = parseFilterNumber(cell.textContent ?? "");
        return value === null ? [] : [value];
    };

    const getCellDateFilterValues = (cell) => {
        if (!cell) {
            return [];
        }

        const value = cell.dataset.sortValue ||
            cell.querySelector("time[datetime]")?.dateTime ||
            getFilterValues(cell).find((candidate) => {
                return /^\d{4}-\d{2}-\d{2}$/.test(String(candidate));
            });
        return value && getDateFilterDate(String(value))
            ? [String(value)]
            : [];
    };

    const filterCriterionOptions = {
        text: [
            ["equals", "Equals"],
            ["not-equal", "Does not equal"],
            ["begins-with", "Begins with"],
            ["ends-with", "Ends with"],
            ["contains", "Contains"],
            ["not-contains", "Does not contain"]
        ],
        number: [
            ["equals", "Equals"],
            ["not-equal", "Does not equal"],
            ["greater-than", "Greater than"],
            ["greater-or-equal", "Greater than or equal to"],
            ["less-than", "Less than"],
            ["less-or-equal", "Less than or equal to"],
            ["between", "Between"]
        ],
        date: [
            ["on", "Is"],
            ["before", "Before"],
            ["after", "After"],
            ["between", "Between"]
        ]
    };

    const isFilterCriterionValid = (filterType, criterion) => {
        if (
            !criterion ||
            !filterCriterionOptions[filterType]?.some(([operator]) => operator === criterion.operator) ||
            typeof criterion.value !== "string" ||
            criterion.value === ""
        ) {
            return false;
        }

        if (criterion.operator === "between") {
            if (typeof criterion.secondValue !== "string" || criterion.secondValue === "") {
                return false;
            }

            if (filterType === "number") {
                const firstValue = parseFilterNumber(criterion.value);
                const secondValue = parseFilterNumber(criterion.secondValue);
                return firstValue !== null &&
                    secondValue !== null &&
                    firstValue <= secondValue;
            }

            return filterType === "date" &&
                getDateFilterDate(criterion.value) !== null &&
                getDateFilterDate(criterion.secondValue) !== null &&
                criterion.value <= criterion.secondValue;
        }

        if (filterType === "number") {
            return parseFilterNumber(criterion.value) !== null;
        }

        if (filterType === "date") {
            return getDateFilterDate(criterion.value) !== null;
        }

        return true;
    };

    const matchesFilterCriterion = (cell, filterType, criterion) => {
        if (filterType === "number") {
            const values = getCellNumberFilterValues(cell);
            const value = parseFilterNumber(criterion.value);
            const secondValue = parseFilterNumber(criterion.secondValue ?? "");
            const predicates = {
                equals: (candidate) => candidate === value,
                "not-equal": (candidate) => candidate !== value,
                "greater-than": (candidate) => candidate > value,
                "greater-or-equal": (candidate) => candidate >= value,
                "less-than": (candidate) => candidate < value,
                "less-or-equal": (candidate) => candidate <= value,
                between: (candidate) => candidate >= value && candidate <= secondValue
            };
            return values.some(predicates[criterion.operator]);
        }

        if (filterType === "date") {
            const values = getCellDateFilterValues(cell);
            const predicates = {
                on: (candidate) => candidate === criterion.value,
                before: (candidate) => candidate < criterion.value,
                after: (candidate) => candidate > criterion.value,
                between: (candidate) => {
                    return candidate >= criterion.value && candidate <= criterion.secondValue;
                }
            };
            return values.some(predicates[criterion.operator]);
        }

        const query = criterion.value.toLocaleLowerCase();
        const predicates = {
            equals: (candidate) => candidate === query,
            "not-equal": (candidate) => candidate !== query,
            "begins-with": (candidate) => candidate.startsWith(query),
            "ends-with": (candidate) => candidate.endsWith(query),
            contains: (candidate) => candidate.includes(query),
            "not-contains": (candidate) => !candidate.includes(query)
        };
        const values = getCellTextFilterValues(cell)
            .map((value) => value.toLocaleLowerCase());
        const matches = values.map(predicates[criterion.operator]);
        return criterion.operator === "not-equal" || criterion.operator === "not-contains"
            ? matches.length > 0 && matches.every(Boolean)
            : matches.some(Boolean);
    };

    const compareValues = (
        leftValue,
        rightValue,
        sortType,
        direction,
        emptyValuesFirst = false
    ) => {
        if (leftValue === "") {
            if (rightValue === "") {
                return 0;
            }

            return emptyValuesFirst ? -direction : 1;
        }

        if (rightValue === "") {
            return emptyValuesFirst ? direction : -1;
        }

        let comparison;

        if (sortType === "number") {
            comparison = Number(leftValue.replace(/,/g, "")) - Number(rightValue.replace(/,/g, ""));
        } else if (sortType === "date") {
            comparison = Date.parse(leftValue) - Date.parse(rightValue);
        } else {
            comparison = collator.compare(leftValue, rightValue);
        }

        if (!Number.isFinite(comparison)) {
            comparison = collator.compare(leftValue, rightValue);
        }

        return comparison * direction;
    };

    document.querySelectorAll("table[data-sortable]").forEach((table) => {
        if (!table.tHead || table.tBodies.length === 0 || table.tHead.rows.length === 0) {
            return;
        }

        const headers = Array.from(table.tHead.rows[0].cells);
        const headerLabels = new Map(headers.map((header) => {
            return [header, header.textContent.trim()];
        }));
        const tableRows = Array.from(table.tBodies).flatMap((body) => Array.from(body.rows));
        const rows = tableRows.filter((row) => !row.hasAttribute("data-row-detail-for"));
        const rowDetails = new Map(rows.map((row) => [row, []]));
        const rowsByGroup = new Map(
            rows
                .filter((row) => row.dataset.rowGroup !== undefined)
                .map((row) => [row.dataset.rowGroup, row])
        );
        tableRows
            .filter((row) => row.dataset.rowDetailFor !== undefined)
            .forEach((detailRow) => {
                const row = rowsByGroup.get(detailRow.dataset.rowDetailFor);
                if (row) {
                    rowDetails.get(row).push(detailRow);
                }
            });
        rows.forEach((row) => {
            const toggle = row.querySelector("[data-row-detail-toggle]");
            if (!toggle) {
                return;
            }

            toggle.addEventListener("click", () => {
                const isExpanded = toggle.getAttribute("aria-expanded") !== "true";
                const action = isExpanded ? "Collapse" : "Expand";
                const characterName = toggle.dataset.characterName;
                const label = characterName
                    ? `${action} note for ${characterName}`
                    : `${action} note`;
                toggle.setAttribute("aria-expanded", String(isExpanded));
                toggle.setAttribute("aria-label", label);
                toggle.title = label;
                row.classList.toggle("character-note-expanded", isExpanded);
                const icon = toggle.querySelector(".character-note-toggle-icon");
                if (icon) {
                    icon.textContent = isExpanded ? "-" : "+";
                }
                rowDetails.get(row).forEach((detailRow) => {
                    detailRow.hidden = row.hidden || !isExpanded;
                });
            });
        });
        const rowCells = new Map(rows.map((row) => [row, Array.from(row.cells)]));
        const emptyStateBody = table.tBodies[table.tBodies.length - 1];
        const emptyStateRow = emptyStateBody.insertRow();
        emptyStateRow.className = "table-empty-state";
        emptyStateRow.hidden = true;
        const emptyStateCell = emptyStateRow.insertCell();
        emptyStateCell.colSpan = headers.length;
        const selectedValuesByColumn = new Map();
        const filterValuesByGroupByColumn = new Map();
        const filterCriteriaByColumn = new Map();
        const filterTypesByColumn = new Map();
        const sortActionsByColumn = new Map();
        let chartFilter = null;
        let readingPeriodFilter = null;
        const tableKey = table.id || "table";
        const itemName = table.id
            ? table.id.replace(/-table$/, "").replace(/-/g, " ")
            : "items";
        const sortParameter = `relac.sort.${tableKey}`;
        const columnOrderParameter = `relac.order.${tableKey}`;
        const hiddenColumnsParameter = `relac.columns.${tableKey}`;
        const columnKeyCounts = new Map();
        const columnKeys = headers.map((header) => {
            const label = header.textContent.trim();
            const occurrence = (columnKeyCounts.get(label) ?? 0) + 1;
            columnKeyCounts.set(label, occurrence);
            return `${label}:${occurrence}`;
        });
        const columnIndexesByKey = new Map(columnKeys.map((key, index) => [key, index]));
        let columnOrder = Array.from(headers.keys());
        try {
            const savedOrder = JSON.parse(localStorage.getItem(columnOrderParameter) ?? "[]");
            if (Array.isArray(savedOrder)) {
                const restoredOrder = [];
                savedOrder.forEach((key) => {
                    const columnIndex = columnIndexesByKey.get(key);
                    if (columnIndex !== undefined && !restoredOrder.includes(columnIndex)) {
                        restoredOrder.push(columnIndex);
                    }
                });
                columnOrder = [
                    ...restoredOrder,
                    ...Array.from(headers.keys()).filter((index) => !restoredOrder.includes(index))
                ];
            }
        } catch {
        }
        const defaultColumnWidths = headers.map((header) => header.getBoundingClientRect().width);
        const columnWidthsParameter = `relac.widths.${tableKey}`;
        const columnGroup = document.createElement("colgroup");
        const columns = headers.map(() => document.createElement("col"));
        columnGroup.append(...columns);
        table.insertBefore(columnGroup, table.firstChild);
        const applyColumnOrder = () => {
            const headerRow = table.tHead.rows[0];
            columnOrder.forEach((columnIndex) => headerRow.append(headers[columnIndex]));
            columnOrder.forEach((columnIndex) => columnGroup.append(columns[columnIndex]));
            rows.forEach((row) => {
                const cells = rowCells.get(row);
                columnOrder.forEach((columnIndex) => row.append(cells[columnIndex]));
            });
        };
        let savedColumnWidths = {};
        try {
            const parsedWidths = JSON.parse(localStorage.getItem(columnWidthsParameter) ?? "{}");
            if (parsedWidths && typeof parsedWidths === "object" && !Array.isArray(parsedWidths)) {
                savedColumnWidths = parsedWidths;
            }
        } catch {
        }
        let hasSavedColumnWidths = false;
        columns.forEach((column, columnIndex) => {
            const width = Number(savedColumnWidths[columnKeys[columnIndex]]);
            if (Number.isFinite(width) && width >= 56) {
                column.style.width = `${width}px`;
                hasSavedColumnWidths = true;
            }
        });
        if (hasSavedColumnWidths) {
            table.style.tableLayout = "fixed";
        }
        applyColumnOrder();
        let hiddenColumnKeys = new Set();
        try {
            const savedColumns = JSON.parse(localStorage.getItem(hiddenColumnsParameter) ?? "[]");
            if (Array.isArray(savedColumns)) {
                hiddenColumnKeys = new Set(savedColumns.filter((key) => typeof key === "string"));
            }
        } catch {
        }
        hiddenColumnKeys = new Set(
            Array.from(hiddenColumnKeys).filter((key) => columnKeys.includes(key))
        );
        if (columnKeys.length > 0 && hiddenColumnKeys.size === columnKeys.length) {
            hiddenColumnKeys.delete(columnKeys[0]);
        }
        const visibilityToggles = new Map();
        const clearActionsByColumn = new Map();
        const resizeHandlesByColumn = new Map();
        const minimumColumnWidth = 56;
        let draggedColumnIndex = -1;
        let suppressSortUntil = 0;
        let isRestoringState = true;
        const tableToolbar = document.createElement("div");
        tableToolbar.className = "table-toolbar";
        const tableCount = document.createElement("p");
        tableCount.className = "table-count";
        tableCount.setAttribute("aria-live", "polite");

        const settingsToggle = document.createElement("button");
        settingsToggle.type = "button";
        settingsToggle.className = "table-settings-toggle";
        settingsToggle.setAttribute("aria-label", `Table settings for ${itemName}`);
        settingsToggle.setAttribute("aria-expanded", "false");
        const settingsMenuId = `${table.id || "sortable-table"}-settings`;
        settingsToggle.setAttribute("aria-controls", settingsMenuId);

        const settingsMenu = document.createElement("div");
        settingsMenu.className = "table-settings-menu";
        settingsMenu.id = settingsMenuId;
        settingsMenu.hidden = true;
        settingsMenu.setAttribute("aria-label", `Table settings for ${itemName}`);

        const resetTableButton = document.createElement("button");
        resetTableButton.type = "button";
        resetTableButton.className = "table-settings-reset";
        resetTableButton.textContent = "Reset table";

        const exportCsvButton = document.createElement("button");
        exportCsvButton.type = "button";
        exportCsvButton.className = "table-settings-export";
        exportCsvButton.textContent = "Export as CSV";

        const visibilityHeading = document.createElement("p");
        visibilityHeading.className = "table-settings-heading";
        visibilityHeading.textContent = "Visible columns";

        const visibilityOptions = document.createElement("div");
        visibilityOptions.className = "table-column-visibility-options";
        settingsMenu.append(
            resetTableButton,
            exportCsvButton,
            visibilityHeading,
            visibilityOptions,
        );
        tableToolbar.append(tableCount);
        const settingsHost = table.closest(".table-card")?.querySelector(".table-card-actions")
            ?? tableToolbar;
        settingsHost.append(settingsToggle, settingsMenu);
        (table.closest(".table-scroll") ?? table).before(tableToolbar);

        exportCsvButton.addEventListener("click", () => {
            const headerCells = Array.from(table.tHead.rows[0].cells);
            const visibleRows = Array.from(table.tBodies)
                .flatMap((body) => Array.from(body.rows))
                .filter((row) => {
                    return !row.hidden && !row.hasAttribute("data-row-detail-for")
                        && !row.classList.contains("table-empty-state");
                });
            const visibleColumnIndexes = headerCells.flatMap((header, index) => {
                return header.hidden ? [] : [index];
            });
            const getSecondaryCells = (cell) => {
                return Array.from(cell.children).filter((child) => {
                    return child.classList.contains("table-secondary-text");
                });
            };
            const getCsvText = (element) => {
                return (element.textContent ?? "").replace(/\s+/g, " ").trim();
            };
            const columns = visibleColumnIndexes.map((columnIndex) => {
                const header = headerCells[columnIndex];
                const label = rows
                    .map((row) => row.cells[columnIndex].dataset.csvLabel)
                    .find(Boolean) || headerLabels.get(header);
                const secondaryLabels = [];
                rows.forEach((row) => {
                    getSecondaryCells(row.cells[columnIndex]).forEach((cell, index) => {
                        secondaryLabels[index] ||= cell.dataset.csvLabel
                            || `${label} (secondary${index > 0 ? ` ${index + 1}` : ""})`;
                    });
                });
                const isDate = header.dataset.sortType === "date"
                    || header.dataset.filterType === "date";
                return { columnIndex, label, secondaryLabels, isDate };
            });
            const csvRows = [
                columns.flatMap(({ label, secondaryLabels }) => [
                    label,
                    ...secondaryLabels
                ]),
                ...visibleRows.map((row) => columns.flatMap((column) => {
                    const cell = row.cells[column.columnIndex];
                    const secondaryCells = getSecondaryCells(cell);
                    const primaryCell = cell.cloneNode(true);
                    getSecondaryCells(primaryCell).forEach((secondaryCell) => {
                        secondaryCell.remove();
                    });
                    const sortValue = cell.dataset.sortValue ?? "";
                    const value = column.isDate && /^\d{4}-\d{2}-\d{2}$/.test(sortValue)
                        ? sortValue
                        : getCsvText(primaryCell);
                    return [
                        value,
                        ...column.secondaryLabels.map((_, index) => {
                            return secondaryCells[index]
                                ? getCsvText(secondaryCells[index])
                                : "";
                        })
                    ];
                }))
            ];
            const csv = csvRows
                .map((values) => values.map((value) => {
                    return `"${value.replace(/"/g, '""')}"`;
                }).join(","))
                .join("\r\n");
            const downloadUrl = URL.createObjectURL(
                new Blob([`\uFEFF${csv}`], { type: "text/csv;charset=utf-8" })
            );
            const downloadLink = document.createElement("a");
            downloadLink.href = downloadUrl;
            downloadLink.download = `${table.id || "table"}.csv`;
            document.body.append(downloadLink);
            downloadLink.click();
            downloadLink.remove();
            window.setTimeout(() => URL.revokeObjectURL(downloadUrl), 0);
            settingsMenu.hidden = true;
            settingsToggle.setAttribute("aria-expanded", "false");
        });

        const getNextVisibleColumnIndex = (columnIndex) => {
            const currentPosition = columnOrder.indexOf(columnIndex);
            return columnOrder.slice(currentPosition + 1).find((candidateIndex) => {
                return !headers[candidateIndex].hidden;
            }) ?? -1;
        };

        const persistColumnOrder = () => {
            try {
                localStorage.setItem(
                    columnOrderParameter,
                    JSON.stringify(columnOrder.map((columnIndex) => columnKeys[columnIndex]))
                );
            } catch {
            }
        };

        const moveColumn = (sourceIndex, targetIndex, insertAfter) => {
            const sourcePosition = columnOrder.indexOf(sourceIndex);
            let targetPosition = columnOrder.indexOf(targetIndex);
            if (sourcePosition === -1 || targetPosition === -1 || sourceIndex === targetIndex) {
                return;
            }

            const [movedIndex] = columnOrder.splice(sourcePosition, 1);
            if (sourcePosition < targetPosition) {
                targetPosition -= 1;
            }
            columnOrder.splice(targetPosition + Number(insertAfter), 0, movedIndex);
            applyColumnOrder();
            updateColumnVisibility();
            persistColumnOrder();
        };

        const getColumnWidth = (columnIndex) => {
            return Number.parseFloat(columns[columnIndex].style.width) ||
                headers[columnIndex].getBoundingClientRect().width ||
                defaultColumnWidths[columnIndex];
        };

        const initializeColumnWidths = () => {
            headers.forEach((header, columnIndex) => {
                const width = header.hidden
                    ? getColumnWidth(columnIndex)
                    : header.getBoundingClientRect().width;
                if (width > 0) {
                    columns[columnIndex].style.width = `${width}px`;
                }
                columns[columnIndex].hidden = header.hidden;
            });
            table.style.tableLayout = "fixed";
        };

        const resizeColumnPair = (columnIndex, nextColumnIndex, firstWidth, secondWidth, delta) => {
            const appliedDelta = Math.max(
                minimumColumnWidth - firstWidth,
                Math.min(delta, secondWidth - minimumColumnWidth)
            );
            const resizedWidth = firstWidth + appliedDelta;
            columns[columnIndex].style.width = `${resizedWidth}px`;
            columns[nextColumnIndex].style.width = `${secondWidth - appliedDelta}px`;
            const handle = resizeHandlesByColumn.get(columnIndex);
            handle?.setAttribute("aria-valuenow", String(Math.round(resizedWidth)));
        };

        const persistColumnWidths = () => {
            const widths = Object.fromEntries(columns.map((column, columnIndex) => {
                return [columnKeys[columnIndex], getColumnWidth(columnIndex)];
            }));
            try {
                localStorage.setItem(columnWidthsParameter, JSON.stringify(widths));
            } catch {
            }
        };

        const updateColumnVisibility = () => {
            let visibleColumnCount = 0;
            headers.forEach((header, columnIndex) => {
                const isHidden = hiddenColumnKeys.has(columnKeys[columnIndex]);
                header.hidden = isHidden;
                columns[columnIndex].hidden = isHidden;
                rows.forEach((row) => {
                    const cell = rowCells.get(row)[columnIndex];
                    if (cell) {
                        cell.hidden = isHidden;
                    }
                });
                if (!isHidden) {
                    visibleColumnCount += 1;
                }
            });
            rowDetails.forEach((detailRows) => {
                detailRows.forEach((row) => {
                    const cell = row.cells[0];
                    if (cell) {
                        cell.colSpan = Math.max(1, visibleColumnCount);
                    }
                });
            });
            emptyStateCell.colSpan = Math.max(1, visibleColumnCount);
            visibilityToggles.forEach(({ checkbox, key }) => {
                checkbox.checked = !hiddenColumnKeys.has(key);
                checkbox.disabled = checkbox.checked && visibleColumnCount === 1;
            });
            resizeHandlesByColumn.forEach((handle, columnIndex) => {
                const nextColumnIndex = getNextVisibleColumnIndex(columnIndex);
                handle.hidden = nextColumnIndex === -1;
                handle.setAttribute("aria-valuenow", String(Math.round(getColumnWidth(columnIndex))));
            });
        };

        const persistColumnVisibility = () => {
            try {
                localStorage.setItem(hiddenColumnsParameter, JSON.stringify(Array.from(hiddenColumnKeys)));
            } catch {
            }
        };

        const positionSettingsMenu = () => {
            if (settingsMenu.hidden) {
                return;
            }

            const toggleRect = settingsToggle.getBoundingClientRect();
            const menuHeight = settingsMenu.offsetHeight;
            const menuWidth = settingsMenu.offsetWidth;
            const top = toggleRect.bottom + menuHeight + 8 <= window.innerHeight
                ? toggleRect.bottom + 4
                : Math.max(8, toggleRect.top - menuHeight - 4);
            const left = Math.max(
                8,
                Math.min(toggleRect.right - menuWidth, window.innerWidth - menuWidth - 8)
            );

            settingsMenu.style.top = `${top}px`;
            settingsMenu.style.left = `${left}px`;
        };

        settingsToggle.addEventListener("click", () => {
            settingsMenu.hidden = !settingsMenu.hidden;
            settingsToggle.setAttribute("aria-expanded", String(!settingsMenu.hidden));
            positionSettingsMenu();
        });

        settingsMenu.addEventListener("keydown", (event) => {
            if (event.key === "Escape") {
                settingsMenu.hidden = true;
                settingsToggle.setAttribute("aria-expanded", "false");
                settingsToggle.focus();
            }
        });

        window.addEventListener("resize", positionSettingsMenu);
        window.addEventListener("scroll", positionSettingsMenu, true);

        const updateRows = () => {
            let visibleCount = 0;
            rows.forEach((row) => {
                const toggle = row.querySelector("[data-row-detail-toggle]");
                const isExpanded = toggle?.getAttribute("aria-expanded") === "true";
                const isHiddenByTableFilters = !matchesChartFilter(row)
                    || Array.from(selectedValuesByColumn).some(([columnIndex, selectedValues]) => {
                    const criterion = filterCriteriaByColumn.get(columnIndex);
                    if (selectedValues.size === 0 && !criterion) {
                        return false;
                    }

                    const cell = rowCells.get(row)[columnIndex];
                    let matchesSelectedValues = true;
                    if (selectedValues.size > 0) {
                        if (filterTypesByColumn.get(columnIndex) === "date") {
                            matchesSelectedValues = getColumnFilterValues(cell, true)
                                .some((value) => selectedValues.has(value));
                        } else {
                            const selectedGroups = Array.from(
                                filterValuesByGroupByColumn.get(columnIndex) ?? [],
                            ).flatMap(([groupLabel, groupValues]) => {
                                const selectedGroupValues = Array.from(groupValues)
                                    .filter((value) => selectedValues.has(
                                        getFilterSelectionKey(groupLabel, value),
                                    ));
                                return selectedGroupValues.length > 0
                                    ? [[groupLabel, new Set(selectedGroupValues)]]
                                    : [];
                            });
                            const cellGroups = getFilterGroups(cell);
                            matchesSelectedValues = selectedGroups.every(([groupLabel, groupValues]) => {
                                const values = cellGroups[groupLabel];
                                return Array.isArray(values) && values.some(
                                    (value) => groupValues.has(String(value)),
                                );
                            });
                        }
                    }

                    return !matchesSelectedValues || Boolean(
                        criterion && !matchesFilterCriterion(
                            cell,
                            filterTypesByColumn.get(columnIndex),
                            criterion,
                        ),
                    );
                });
                const isHiddenByReadingPeriod = !matchesReadingPeriodFilter(row);
                if (row.querySelector("[data-chart-state]")) {
                    row.dataset.chartVisibleWithoutPeriod = String(
                        !isHiddenByTableFilters
                    );
                }
                const isHidden = isHiddenByTableFilters || isHiddenByReadingPeriod;
                row.hidden = isHidden;
                rowDetails.get(row).forEach((detailRow) => {
                    detailRow.hidden = isHidden || !isExpanded;
                });
                if (!isHidden) {
                    visibleCount += 1;
                }
            });
            const itemLabel = rows.length === 1 ? "item" : "items";
            tableCount.textContent = `${visibleCount} of ${rows.length} ${itemLabel}`;
            emptyStateCell.textContent = rows.length === 0
                ? `No ${itemName} to display.`
                : `No ${itemName} match the current filters.`;
            emptyStateRow.hidden = visibleCount > 0;
            table.dispatchEvent(new CustomEvent("relac:chart-filter-changed", {
                detail: chartFilter
            }));
            table.dispatchEvent(new CustomEvent("relac:rows-updated"));
        };

        const matchesChartFilter = (row) => {
            if (!chartFilter) {
                return true;
            }
            if (chartFilter.row) {
                return chartFilter.row === row;
            }

            if (chartFilter.startDate && chartFilter.endDate) {
                const chartData = row.querySelector("[data-chart-state]");
                const endDate = chartData?.dataset.chartEndDate;
                return chartData?.dataset.chartState === "finished"
                    && /^\d{4}-\d{2}-\d{2}$/.test(endDate || "")
                    && endDate >= chartFilter.startDate
                    && endDate < chartFilter.endDate;
            }

            const chartValues = JSON.parse(row.dataset.chartValues || "{}");
            const values = chartValues[chartFilter.dimension];
            const valuesForRow = new Set(
                Array.isArray(values)
                    ? values.map(String).filter(Boolean)
                    : []
            );
            if (valuesForRow.size === 0) {
                valuesForRow.add("Unspecified");
            }
            return valuesForRow.has(chartFilter.value);
        };

        const matchesReadingPeriodFilter = (row) => {
            if (!readingPeriodFilter) {
                return true;
            }
            const chartData = row.querySelector("[data-chart-state]");
            const endDate = chartData?.dataset.chartEndDate;
            return chartData?.dataset.chartState === "finished"
                && /^\d{4}-\d{2}-\d{2}$/.test(endDate || "")
                && endDate >= readingPeriodFilter.startDate
                && endDate < readingPeriodFilter.endDate;
        };

        table.addEventListener("relac:chart-filter", (event) => {
            const requestedFilter = event.detail;
            if (!requestedFilter || requestedFilter.clear) {
                chartFilter = null;
            } else {
                const sameFilter = chartFilter && (
                    chartFilter.row || requestedFilter.row
                        ? chartFilter.row === requestedFilter.row
                        : chartFilter.startDate || requestedFilter.startDate
                            ? chartFilter.startDate === requestedFilter.startDate
                                && chartFilter.endDate === requestedFilter.endDate
                        : chartFilter.dimension === requestedFilter.dimension
                            && chartFilter.value === requestedFilter.value
                );
                chartFilter = sameFilter ? null : requestedFilter;
            }
            updateRows();
        });

        table.addEventListener("relac:reading-period-filter", (event) => {
            const requestedFilter = event.detail;
            const nextFilter = requestedFilter?.startDate && requestedFilter?.endDate
                ? requestedFilter
                : null;
            if (
                readingPeriodFilter?.startDate === nextFilter?.startDate
                && readingPeriodFilter?.endDate === nextFilter?.endDate
            ) {
                return;
            }
            readingPeriodFilter = nextFilter;
            updateRows();
        });

        headers.forEach((header, columnIndex) => {
            if (header.tagName !== "TH") {
                return;
            }

            const label = header.textContent.trim();
            const columnCells = rows.map((row) => rowCells.get(row)[columnIndex]);
            const filterType = getFilterType(header);
            const isDateFilter = filterType === "date";
            const isNumberFilter = filterType === "number";
            filterTypesByColumn.set(columnIndex, filterType);
            const columnLabel = document.createElement("span");
            columnLabel.className = "table-column-label";
            columnLabel.setAttribute("tabindex", "0");
            columnLabel.setAttribute("aria-keyshortcuts", "Alt+ArrowLeft Alt+ArrowRight");
            while (header.firstChild) {
                columnLabel.append(header.firstChild);
            }

            const headerControls = document.createElement("div");
            headerControls.className = "table-header-controls";

            const columnFilter = document.createElement("div");
            columnFilter.className = "table-column-filter";

            const resizeHandle = document.createElement("div");
            resizeHandle.className = "table-column-resize-handle";
            resizeHandle.setAttribute("role", "separator");
            resizeHandle.setAttribute("aria-orientation", "vertical");
            resizeHandle.setAttribute("aria-label", `Resize ${label} column`);
            resizeHandle.setAttribute("aria-valuemin", String(minimumColumnWidth));
            resizeHandle.setAttribute("tabindex", "0");
            resizeHandlesByColumn.set(columnIndex, resizeHandle);

            resizeHandle.addEventListener("pointerdown", (event) => {
                if (event.button !== 0) {
                    return;
                }

                const nextColumnIndex = getNextVisibleColumnIndex(columnIndex);
                if (nextColumnIndex === -1) {
                    return;
                }

                event.preventDefault();
                event.stopPropagation();
                const firstWidth = header.getBoundingClientRect().width;
                const secondWidth = headers[nextColumnIndex].getBoundingClientRect().width;
                initializeColumnWidths();
                const startX = event.clientX;
                resizeHandle.setPointerCapture(event.pointerId);

                const finishResize = () => {
                    resizeHandle.removeEventListener("pointermove", onPointerMove);
                    resizeHandle.removeEventListener("pointerup", finishResize);
                    resizeHandle.removeEventListener("pointercancel", finishResize);
                    if (resizeHandle.hasPointerCapture(event.pointerId)) {
                        resizeHandle.releasePointerCapture(event.pointerId);
                    }
                    persistColumnWidths();
                };

                const onPointerMove = (moveEvent) => {
                    resizeColumnPair(
                        columnIndex,
                        nextColumnIndex,
                        firstWidth,
                        secondWidth,
                        moveEvent.clientX - startX
                    );
                };

                resizeHandle.addEventListener("pointermove", onPointerMove);
                resizeHandle.addEventListener("pointerup", finishResize);
                resizeHandle.addEventListener("pointercancel", finishResize);
            });

            resizeHandle.addEventListener("keydown", (event) => {
                if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") {
                    return;
                }

                const nextColumnIndex = getNextVisibleColumnIndex(columnIndex);
                if (nextColumnIndex === -1) {
                    return;
                }

                event.preventDefault();
                event.stopPropagation();
                initializeColumnWidths();
                resizeColumnPair(
                    columnIndex,
                    nextColumnIndex,
                    getColumnWidth(columnIndex),
                    getColumnWidth(nextColumnIndex),
                    event.key === "ArrowRight" ? 10 : -10
                );
                persistColumnWidths();
            });

            const filterToggle = document.createElement("button");
            filterToggle.type = "button";
            filterToggle.className = "table-column-filter-toggle";
            filterToggle.setAttribute("aria-label", `Column settings for ${label}`);
            filterToggle.setAttribute("aria-expanded", "false");

            const filterCount = document.createElement("span");
            filterCount.className = "table-column-filter-count";
            filterCount.hidden = true;
            filterToggle.append(filterCount);

            const filterMenuId = `${table.id || "sortable-table"}-filter-${columnIndex}`;
            filterToggle.setAttribute("aria-controls", filterMenuId);
            columnFilter.append(filterToggle);

            const filterMenu = document.createElement("div");
            filterMenu.className = "table-column-filter-menu";
            filterMenu.id = filterMenuId;
            filterMenu.hidden = true;

            const filterActions = document.createElement("div");
            filterActions.className = "table-column-filter-actions";

            const sortAction = document.createElement("button");
            sortAction.type = "button";
            sortAction.className = "table-column-sort-action";
            sortAction.textContent = "Sort ascending";
            sortActionsByColumn.set(columnIndex, sortAction);

            const search = document.createElement("input");
            search.type = "search";
            search.className = "table-column-filter-search";
            search.placeholder = "Search values";
            search.setAttribute("aria-label", `Search ${label} values`);

            const selectAllButton = document.createElement("button");
            selectAllButton.type = "button";
            selectAllButton.className = "table-column-filter-clear";
            selectAllButton.textContent = isDateFilter ? "Select matching" : "Select all";
            selectAllButton.disabled = true;

            const clearFilterButton = document.createElement("button");
            clearFilterButton.type = "button";
            clearFilterButton.className = "table-column-filter-clear";
            clearFilterButton.textContent = "Clear filter";
            clearFilterButton.disabled = true;

            filterActions.append(search, selectAllButton, clearFilterButton);

            const criteriaDetails = document.createElement("details");
            criteriaDetails.className = "table-column-filter-criteria";
            const criteriaSummary = document.createElement("summary");
            const criteriaTypeLabel = isDateFilter
                ? "Date filters"
                : isNumberFilter
                    ? "Number filters"
                    : "Text filters";
            const isPercentFilter = isNumberFilter && (
                header.dataset.filterUnit === "percent" ||
                columnCells.some((cell) => /%\s*$/.test(getCellValue(cell)))
            );
            criteriaSummary.textContent = isPercentFilter
                ? `${criteriaTypeLabel} (%)`
                : criteriaTypeLabel;

            const criteriaControls = document.createElement("div");
            criteriaControls.className = "table-column-filter-criteria-controls";
            const criteriaOperator = document.createElement("select");
            criteriaOperator.setAttribute("aria-label", `${criteriaTypeLabel} for ${label}`);
            filterCriterionOptions[filterType].forEach(([value, optionLabel]) => {
                const option = document.createElement("option");
                option.value = value;
                option.textContent = optionLabel;
                criteriaOperator.append(option);
            });

            const criteriaValue = document.createElement("input");
            criteriaValue.type = isDateFilter ? "date" : isNumberFilter ? "number" : "text";
            criteriaValue.setAttribute("aria-label", `Filter value for ${label}`);
            if (isNumberFilter) {
                criteriaValue.step = "any";
            }
            if (isPercentFilter) {
                criteriaValue.placeholder = "Value (%)";
            }

            const criteriaSecondValue = document.createElement("input");
            criteriaSecondValue.type = criteriaValue.type;
            criteriaSecondValue.setAttribute("aria-label", `Second filter value for ${label}`);
            criteriaSecondValue.hidden = true;
            if (isNumberFilter) {
                criteriaSecondValue.step = "any";
            }
            if (isPercentFilter) {
                criteriaSecondValue.placeholder = "Through (%)";
            }

            const applyCriteriaButton = document.createElement("button");
            applyCriteriaButton.type = "button";
            applyCriteriaButton.className = "table-column-filter-clear";
            applyCriteriaButton.textContent = "Apply";
            applyCriteriaButton.disabled = true;

            const clearCriteriaButton = document.createElement("button");
            clearCriteriaButton.type = "button";
            clearCriteriaButton.className = "table-column-filter-clear";
            clearCriteriaButton.textContent = "Clear criteria";
            clearCriteriaButton.disabled = true;
            criteriaControls.append(
                criteriaOperator,
                criteriaValue,
                criteriaSecondValue,
                applyCriteriaButton,
                clearCriteriaButton,
            );
            criteriaDetails.append(criteriaSummary, criteriaControls);

            const options = document.createElement("div");
            options.className = "table-column-filter-options";

            const visibilityOption = document.createElement("label");
            visibilityOption.className = "table-column-visibility-option";
            const visibilityCheckbox = document.createElement("input");
            visibilityCheckbox.type = "checkbox";
            visibilityCheckbox.checked = !hiddenColumnKeys.has(columnKeys[columnIndex]);
            const visibilityLabel = document.createElement("span");
            visibilityLabel.textContent = label;
            visibilityOption.append(visibilityCheckbox, visibilityLabel);
            visibilityOptions.append(visibilityOption);
            visibilityToggles.set(columnIndex, {
                checkbox: visibilityCheckbox,
                key: columnKeys[columnIndex]
            });
            visibilityCheckbox.addEventListener("change", () => {
                if (visibilityCheckbox.checked) {
                    hiddenColumnKeys.delete(columnKeys[columnIndex]);
                } else {
                    const visibleCount = headers.filter((candidate, candidateIndex) => {
                        return candidateIndex !== columnIndex &&
                            !hiddenColumnKeys.has(columnKeys[candidateIndex]);
                    }).length;
                    if (visibleCount === 0) {
                        visibilityCheckbox.checked = true;
                        return;
                    }
                    hiddenColumnKeys.add(columnKeys[columnIndex]);
                }

                updateColumnVisibility();
                persistColumnVisibility();
            });

            const selectedValues = new Set();
            selectedValuesByColumn.set(columnIndex, selectedValues);
            const filterParameter = `relac.filter.${tableKey}.${columnIndex}`;
            const criteriaParameter = `relac.filterCriteria.${tableKey}.${columnIndex}`;
            let activeCriterion = null;
            const savedCriterionValue = pageUrl.searchParams.get(criteriaParameter);
            if (savedCriterionValue) {
                try {
                    const savedCriterion = JSON.parse(savedCriterionValue);
                    if (isFilterCriterionValid(filterType, savedCriterion)) {
                        activeCriterion = savedCriterion;
                        filterCriteriaByColumn.set(columnIndex, activeCriterion);
                    }
                } catch {
                }
            }
            const savedValues = new Set(pageUrl.searchParams.getAll(filterParameter).map((value) => {
                return isDateFilter && /^\d{4}-\d{2}-\d{2}$/.test(value)
                    ? `date:${value}`
                    : value;
            }));
            const savedSelectionKeys = new Set();
            const legacySavedValues = new Set();
            savedValues.forEach((value) => {
                if (isDateFilter) {
                    savedSelectionKeys.add(value);
                    return;
                }

                try {
                    const parsedValue = JSON.parse(value);
                    if (
                        Array.isArray(parsedValue) &&
                        parsedValue.length === 2 &&
                        parsedValue.every((part) => typeof part === "string")
                    ) {
                        savedSelectionKeys.add(
                            getFilterSelectionKey(parsedValue[0], parsedValue[1]),
                        );
                        return;
                    }
                } catch {
                }

                legacySavedValues.add(value);
            });

            const valuesByGroup = new Map();
            rows.forEach((row) => {
                const cell = rowCells.get(row)[columnIndex];
                const groups = isDateFilter
                    ? getDateFilterGroups(cell)
                    : getFilterGroups(cell);
                let hasGroupedValues = false;
                Object.entries(groups).forEach(([groupLabel, groupValues]) => {
                    if (!Array.isArray(groupValues) || groupValues.length === 0) {
                        return;
                    }

                    hasGroupedValues = true;
                    if (!valuesByGroup.has(groupLabel)) {
                        valuesByGroup.set(groupLabel, new Set());
                    }
                    groupValues.forEach((value) => valuesByGroup.get(groupLabel).add(String(value)));
                });

                if (!hasGroupedValues) {
                    if (!valuesByGroup.has("")) {
                        valuesByGroup.set("", new Set());
                    }
                    getColumnFilterValues(cell, isDateFilter).forEach((value) => valuesByGroup.get("").add(value));
                }
            });

            filterValuesByGroupByColumn.set(columnIndex, valuesByGroup);

            const sortFilterValues = (values) => Array.from(values).sort((left, right) => {
                if (left === "") {
                    return right === "" ? 0 : -1;
                }

                if (right === "") {
                    return 1;
                }

                return collator.compare(left, right);
            });

            const checkboxes = [];
            const checkboxesBySelectionKey = new Map();
            valuesByGroup.forEach((groupValues, groupLabel) => {
                const groupOptions = document.createElement("div");
                groupOptions.className = "table-column-filter-group";
                if (groupLabel) {
                    const groupHeading = document.createElement("p");
                    groupHeading.className = "table-column-filter-group-heading";
                    groupHeading.textContent = groupLabel;
                    groupOptions.append(groupHeading);
                }

                sortFilterValues(groupValues).forEach((value) => {
                    const selectionKey = isDateFilter
                        ? value
                        : getFilterSelectionKey(groupLabel, value);
                    const option = document.createElement("label");
                    option.className = "table-column-filter-option";

                    const checkbox = document.createElement("input");
                    checkbox.type = "checkbox";
                    checkbox.value = value;

                    const optionLabel = document.createElement("span");
                    optionLabel.textContent = isDateFilter
                        ? getDateFilterOptionLabel(value)
                        : value || "No value";

                    option.append(checkbox, optionLabel);
                    groupOptions.append(option);
                    const entry = { checkbox, option, selectionKey, value };
                    checkboxes.push(entry);
                    if (!checkboxesBySelectionKey.has(selectionKey)) {
                        checkboxesBySelectionKey.set(selectionKey, []);
                    }
                    checkboxesBySelectionKey.get(selectionKey).push(entry);

                    checkbox.addEventListener("change", () => {
                        checkboxesBySelectionKey.get(selectionKey).forEach(({ checkbox: matchingCheckbox }) => {
                            matchingCheckbox.checked = checkbox.checked;
                        });
                        if (checkbox.checked) {
                            selectedValues.add(selectionKey);
                        } else {
                            selectedValues.delete(selectionKey);
                        }

                        updateSummary();
                        updateRows();
                        updateQueryValues(filterParameter, Array.from(selectedValues));
                    });
                });

                options.append(groupOptions);
            });

            const updateSummary = () => {
                const count = selectedValues.size;
                const activeFilterCount = count + (activeCriterion ? 1 : 0);
                filterToggle.setAttribute(
                    "aria-label",
                    activeFilterCount === 0
                        ? `Column settings for ${label}`
                        : `Column settings for ${label}, ${activeFilterCount} filters active`
                );
                filterCount.textContent = activeFilterCount === 0
                    ? ""
                    : String(activeFilterCount);
                filterCount.hidden = activeFilterCount === 0;
                selectAllButton.disabled = checkboxes
                    .filter(({ option }) => !option.hidden)
                    .every(({ selectionKey }) => selectedValues.has(selectionKey));
                clearFilterButton.disabled = activeFilterCount === 0;
            };

            if (activeCriterion) {
                criteriaDetails.open = true;
                criteriaOperator.value = activeCriterion.operator;
                criteriaValue.value = activeCriterion.value;
                criteriaSecondValue.value = activeCriterion.secondValue ?? "";
            }

            const updateCriteriaControls = () => {
                criteriaSecondValue.hidden = criteriaOperator.value !== "between";
                const criterion = {
                    operator: criteriaOperator.value,
                    value: criteriaValue.value
                };
                if (!criteriaSecondValue.hidden) {
                    criterion.secondValue = criteriaSecondValue.value;
                }
                applyCriteriaButton.disabled = !isFilterCriterionValid(filterType, criterion);
                clearCriteriaButton.disabled = !activeCriterion;
            };

            criteriaOperator.addEventListener("change", updateCriteriaControls);
            criteriaValue.addEventListener("input", updateCriteriaControls);
            criteriaSecondValue.addEventListener("input", updateCriteriaControls);
            applyCriteriaButton.addEventListener("click", () => {
                const criterion = {
                    operator: criteriaOperator.value,
                    value: criteriaValue.value
                };
                if (criteriaOperator.value === "between") {
                    criterion.secondValue = criteriaSecondValue.value;
                }
                if (!isFilterCriterionValid(filterType, criterion)) {
                    return;
                }

                activeCriterion = criterion;
                filterCriteriaByColumn.set(columnIndex, activeCriterion);
                updateCriteriaControls();
                updateSummary();
                updateRows();
                updateQueryValues(criteriaParameter, [JSON.stringify(activeCriterion)]);
            });

            const clearActiveCriteria = () => {
                activeCriterion = null;
                filterCriteriaByColumn.delete(columnIndex);
                criteriaValue.value = "";
                criteriaSecondValue.value = "";
                criteriaOperator.value = filterCriterionOptions[filterType][0][0];
                updateCriteriaControls();
                updateQueryValues(criteriaParameter, []);
            };

            clearCriteriaButton.addEventListener("click", () => {
                clearActiveCriteria();
                updateSummary();
                updateRows();
            });

            checkboxes.forEach(({ checkbox, selectionKey, value }) => {
                if (
                    savedSelectionKeys.has(selectionKey) ||
                    (!isDateFilter && legacySavedValues.has(value))
                ) {
                    checkbox.checked = true;
                    selectedValues.add(selectionKey);
                }
            });
            updateCriteriaControls();
            updateSummary();

            search.addEventListener("input", () => {
                const query = search.value.trim().toLocaleLowerCase();
                checkboxes.forEach(({ option, value }) => {
                    option.hidden = isDateFilter
                        ? !matchesDateFilter(value, query)
                        : !option.textContent.toLocaleLowerCase().includes(query);
                });
                options.querySelectorAll(".table-column-filter-group").forEach((group) => {
                    group.hidden = !group.querySelector(".table-column-filter-option:not([hidden])");
                });
                updateSummary();
            });

            selectAllButton.addEventListener("click", () => {
                const valuesToSelect = checkboxes
                    .filter(({ option }) => !option.hidden)
                    .map(({ selectionKey }) => selectionKey);
                valuesToSelect.forEach((selectionKey) => {
                    selectedValues.add(selectionKey);
                    checkboxesBySelectionKey.get(selectionKey).forEach(({ checkbox }) => {
                        checkbox.checked = true;
                    });
                });

                updateSummary();
                updateRows();
                updateQueryValues(filterParameter, Array.from(selectedValues));
            });

            clearFilterButton.addEventListener("click", () => {
                checkboxes.forEach(({ checkbox, selectionKey }) => {
                    checkbox.checked = false;
                    selectedValues.delete(selectionKey);
                });

                clearActiveCriteria();
                updateSummary();
                updateRows();
                updateQueryValues(filterParameter, Array.from(selectedValues));
            });
            clearActionsByColumn.set(columnIndex, clearFilterButton);

            const positionFilterMenu = () => {
                if (filterMenu.hidden) {
                    return;
                }

                const toggleRect = filterToggle.getBoundingClientRect();
                const menuHeight = filterMenu.offsetHeight;
                const menuWidth = filterMenu.offsetWidth;
                const top = toggleRect.bottom + menuHeight + 8 <= window.innerHeight
                    ? toggleRect.bottom + 4
                    : Math.max(8, toggleRect.top - menuHeight - 4);
                const left = Math.max(
                    8,
                    Math.min(toggleRect.left, window.innerWidth - menuWidth - 8)
                );

                filterMenu.style.top = `${top}px`;
                filterMenu.style.left = `${left}px`;
            };

            filterToggle.addEventListener("click", () => {
                filterMenu.hidden = !filterMenu.hidden;
                filterToggle.setAttribute("aria-expanded", String(!filterMenu.hidden));
                positionFilterMenu();
                if (!filterMenu.hidden) {
                    search.focus();
                }
            });

            filterMenu.addEventListener("keydown", (event) => {
                if (event.key === "Escape") {
                    filterMenu.hidden = true;
                    filterToggle.setAttribute("aria-expanded", "false");
                    filterToggle.focus();
                }
            });

            window.addEventListener("resize", positionFilterMenu);
            window.addEventListener("scroll", positionFilterMenu, true);

            filterMenu.append(sortAction, criteriaDetails, filterActions, options);
            columnFilter.append(filterMenu);
            headerControls.append(columnLabel, columnFilter, resizeHandle);
            header.append(headerControls);
            header.setAttribute("aria-sort", "none");
            header.draggable = true;

            columnLabel.addEventListener("keydown", (event) => {
                if (!event.altKey || (event.key !== "ArrowLeft" && event.key !== "ArrowRight")) {
                    return;
                }

                event.preventDefault();
                event.stopPropagation();
                const currentPosition = columnOrder.indexOf(columnIndex);
                const direction = event.key === "ArrowRight" ? 1 : -1;
                const targetIndex = columnOrder[currentPosition + direction];
                if (targetIndex !== undefined) {
                    moveColumn(columnIndex, targetIndex, direction > 0);
                    columnLabel.focus();
                }
            });

            header.addEventListener("dragstart", (event) => {
                if (event.target instanceof Element && event.target.closest(
                    ".table-column-filter, .table-column-resize-handle"
                )) {
                    event.preventDefault();
                    return;
                }

                draggedColumnIndex = columnIndex;
                event.dataTransfer.effectAllowed = "move";
                event.dataTransfer.setData("text/plain", columnKeys[columnIndex]);
                header.classList.add("is-column-dragging");
            });

            header.addEventListener("dragover", (event) => {
                if (draggedColumnIndex === -1 || draggedColumnIndex === columnIndex) {
                    return;
                }

                event.preventDefault();
                event.dataTransfer.dropEffect = "move";
                const rect = header.getBoundingClientRect();
                header.dataset.columnDropPosition = event.clientX < rect.left + rect.width / 2
                    ? "before"
                    : "after";
            });

            header.addEventListener("dragleave", (event) => {
                if (!header.contains(event.relatedTarget)) {
                    delete header.dataset.columnDropPosition;
                }
            });

            header.addEventListener("drop", (event) => {
                if (draggedColumnIndex === -1 || draggedColumnIndex === columnIndex) {
                    return;
                }

                event.preventDefault();
                const rect = header.getBoundingClientRect();
                const insertAfter = event.clientX >= rect.left + rect.width / 2;
                moveColumn(draggedColumnIndex, columnIndex, insertAfter);
                suppressSortUntil = Date.now() + 250;
                headers.forEach((candidate) => {
                    candidate.classList.remove("is-column-dragging");
                    delete candidate.dataset.columnDropPosition;
                });
                draggedColumnIndex = -1;
            });

            header.addEventListener("dragend", () => {
                suppressSortUntil = Date.now() + 250;
                headers.forEach((candidate) => {
                    candidate.classList.remove("is-column-dragging");
                    delete candidate.dataset.columnDropPosition;
                });
                draggedColumnIndex = -1;
            });

            sortAction.addEventListener("click", () => {
                const direction = header.getAttribute("aria-sort") === "ascending" ? -1 : 1;
                const sortType = header.dataset.sortType ?? "auto";
                const values = rows.map((row) => getCellValue(rowCells.get(row)?.[columnIndex]));
                const nonEmptyValues = values.filter((value) => value !== "");
                const numericColumn = sortType === "number" || (
                    sortType === "auto" &&
                    nonEmptyValues.length > 0 &&
                    nonEmptyValues.every(isNumeric)
                );
                const effectiveSortType = numericColumn ? "number" : sortType;

                headers.forEach((candidate, candidateIndex) => {
                    if (candidate.tagName === "TH") {
                        candidate.setAttribute("aria-sort", "none");
                    }

                    const candidateAction = sortActionsByColumn.get(candidateIndex);
                    if (candidateAction) {
                        candidateAction.textContent = "Sort ascending";
                    }
                });
                header.setAttribute("aria-sort", direction === 1 ? "ascending" : "descending");
                sortAction.textContent = direction === 1 ? "Sort descending" : "Sort ascending";
                if (!isRestoringState) {
                    updateQueryValues(sortParameter, [
                        `${columnIndex}:${direction === 1 ? "asc" : "desc"}`
                    ]);
                }

                Array.from(table.tBodies).forEach((body) => {
                    const rows = Array.from(body.rows)
                        .filter((row) => row !== emptyStateRow && !row.hasAttribute("data-row-detail-for"))
                        .map((row, originalIndex) => ({
                            row,
                            originalIndex,
                            value: getCellValue(rowCells.get(row)?.[columnIndex])
                        }));

                    rows.sort((left, right) => {
                        const comparison = compareValues(
                            left.value,
                            right.value,
                            effectiveSortType,
                            direction,
                            header.dataset.sortEmpty === "first"
                        );

                        return comparison === 0
                            ? left.originalIndex - right.originalIndex
                            : comparison;
                    });

                    rows.forEach(({ row }) => {
                        body.append(row);
                        rowDetails.get(row).forEach((detailRow) => {
                            body.append(detailRow);
                        });
                    });
                });
                emptyStateBody.append(emptyStateRow);
            });

            header.addEventListener("click", (event) => {
                if (Date.now() < suppressSortUntil) {
                    return;
                }

                if (event.target instanceof Element && event.target.closest(
                    ".table-column-filter, .table-column-resize-handle"
                )) {
                    return;
                }

                sortAction.click();
            });
        });

        updateColumnVisibility();
        resetTableButton.addEventListener("click", () => {
            table.dispatchEvent(new CustomEvent("relac:chart-filter", {
                detail: { clear: true }
            }));
            table.dispatchEvent(new CustomEvent("relac:reading-period-filter"));
            table.dispatchEvent(new CustomEvent("relac:table-reset"));
            hiddenColumnKeys.clear();
            columnOrder = Array.from(headers.keys());
            try {
                localStorage.removeItem(columnOrderParameter);
                localStorage.removeItem(hiddenColumnsParameter);
                localStorage.removeItem(columnWidthsParameter);
            } catch {
            }
            applyColumnOrder();
            columns.forEach((column) => column.style.removeProperty("width"));
            table.style.removeProperty("table-layout");
            updateColumnVisibility();

            clearActionsByColumn.forEach((clearAction) => clearAction.click());

            const firstColumnIndex = headers.findIndex((header) => header.tagName === "TH");
            const firstSortAction = sortActionsByColumn.get(firstColumnIndex);
            if (firstSortAction) {
                isRestoringState = true;
                headers[firstColumnIndex].setAttribute("aria-sort", "descending");
                firstSortAction.click();
                isRestoringState = false;
            }
            updateQueryValues(sortParameter, []);

            settingsMenu.hidden = true;
            settingsToggle.setAttribute("aria-expanded", "false");
        });

        updateRows();
        const savedSort = pageUrl.searchParams.get(sortParameter)?.match(/^([0-9]+):(asc|desc)$/);
        const savedSortColumnIndex = savedSort ? Number(savedSort[1]) : -1;
        const savedSortAction = sortActionsByColumn.get(savedSortColumnIndex);

        if (savedSort && savedSortAction) {
            headers[savedSortColumnIndex].setAttribute(
                "aria-sort",
                savedSort[2] === "asc" ? "descending" : "ascending"
            );
            savedSortAction.click();
        } else {
            const firstColumnIndex = headers.findIndex((header) => header.tagName === "TH");
            sortActionsByColumn.get(firstColumnIndex)?.click();
        }
        isRestoringState = false;
    });

    document.addEventListener("pointerdown", (event) => {
        const target = event.target;

        if (!(target instanceof Node)) {
            return;
        }

        document.querySelectorAll(
            ".table-column-filter-menu:not([hidden]), .table-settings-menu:not([hidden])"
        ).forEach((menu) => {
            const filter = menu.parentElement;
            if (!filter.contains(target)) {
                menu.hidden = true;
                const toggle = menu.classList.contains("table-settings-menu")
                    ? filter.querySelector(".table-settings-toggle")
                    : filter.querySelector(".table-column-filter-toggle");
                toggle.setAttribute("aria-expanded", "false");
            }
        });
    });
})();