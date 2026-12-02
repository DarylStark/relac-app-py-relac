(() => {
    const canvases = document.querySelectorAll("canvas[data-distribution-table]");
    if (canvases.length === 0 || typeof Chart === "undefined") {
        return;
    }

    const mutedColor = getComputedStyle(document.documentElement)
        .getPropertyValue("--muted").trim();
    const lineColor = getComputedStyle(document.documentElement)
        .getPropertyValue("--focus").trim();
    const pageColor = getComputedStyle(document.documentElement)
        .getPropertyValue("--page").trim();
    const pieColors = ["#3178c6", "#d56751", "#4e916b", "#d4a62f", "#845fa8", "#3e9b9a", "#bd6b98"];

    canvases.forEach((canvas) => {
        const table = document.getElementById(canvas.dataset.distributionTable);
        const chartPanel = canvas.closest("details");
        const chartWrap = canvas.closest(".entity-distribution-chart-wrap");
        const canvasWrap = canvas.parentElement;
        const chartTitle = document.getElementById(`${canvas.id}-title`);
        const typeSelect = document.getElementById(`${canvas.id}-type`);
        const dimensionSelect = document.getElementById(`${canvas.id}-dimension`);
        const dimensionPrompt = document.getElementById(`${canvas.id}-dimension-label`);
        const clearFilterButton = document.getElementById(`${canvas.id}-clear-filter`);
        const emptyState = document.getElementById(`${canvas.id}-empty`);
        if (!table || !chartPanel || !chartWrap || !canvasWrap || !chartTitle || !typeSelect || !dimensionSelect || !dimensionPrompt || !clearFilterButton || !emptyState) {
            return;
        }

        const comparisonDimensions = JSON.parse(
            canvas.dataset.chartComparisonDimensions || "{}"
        );
        let chart;
        let renderedType;
        let renderedComparison;

        const updateChart = () => {
            const counts = new Map();
            const dimension = dimensionSelect.value;
            const visibleRows = Array.from(table.querySelectorAll("tbody tr"))
                .filter((row) => !row.hidden);
            const comparisonLabel = comparisonDimensions[dimension];
            const isComparison = Boolean(comparisonLabel);
            let comparisonRows = [];
            let labels;
            let values;

            if (isComparison) {
                const points = visibleRows.map((row) => {
                    const valuesByDimension = JSON.parse(
                        row.dataset.chartValues || "{}"
                    );
                    return {
                        row,
                        label: row.cells[0]?.textContent.trim() || "Unnamed",
                        qualifier: row.dataset.chartQualifier,
                        value: Number(valuesByDimension[dimension]?.[0])
                    };
                }).filter((point) => Number.isFinite(point.value));
                comparisonRows = points.map((point) => point.row);
                const labelCounts = new Map();
                points.forEach((point) => {
                    labelCounts.set(
                        point.label,
                        (labelCounts.get(point.label) ?? 0) + 1
                    );
                });
                const usedLabels = new Map();
                labels = points.map((point) => {
                    const baseLabel = labelCounts.get(point.label) > 1
                        ? `${point.label} (${point.qualifier || "item"})`
                        : point.label;
                    const occurrence = (usedLabels.get(baseLabel) ?? 0) + 1;
                    usedLabels.set(baseLabel, occurrence);
                    return occurrence > 1
                        ? `${baseLabel} #${occurrence}`
                        : baseLabel;
                });
                values = points.map((point) => point.value);
            } else {
                visibleRows.forEach((row) => {
                    const valuesByDimension = JSON.parse(
                        row.dataset.chartValues || "{}"
                    );
                    const values = valuesByDimension[dimension];
                    const valuesForRow = new Set(
                        Array.isArray(values)
                            ? values.map(String).filter(Boolean)
                            : []
                    );
                    if (valuesForRow.size === 0) {
                        valuesForRow.add("Unspecified");
                    }
                    valuesForRow.forEach((value) => {
                        counts.set(value, (counts.get(value) ?? 0) + 1);
                    });
                });
                labels = Array.from(counts.keys()).sort((left, right) =>
                    left.localeCompare(right, undefined, { numeric: true })
                );
                values = labels.map((label) => counts.get(label));
            }

            if (labels.length === 0) {
                chart?.destroy();
                chart = undefined;
                renderedType = undefined;
                renderedComparison = undefined;
                chartWrap.classList.remove(
                    "entity-distribution-chart-wrap--comparison"
                );
                canvasWrap.style.height = "";
                canvas.hidden = true;
                emptyState.hidden = false;
                return;
            }

            const chartType = typeSelect.value;
            const isPie = chartType === "pie";
            const dimensionLabel = dimensionSelect.selectedOptions[0].textContent;
            const entityLabel = canvas.dataset.distributionEntity;
            const maxLabelCharacters = canvas.clientWidth < 480 ? 18 : 34;
            const wrapLabel = (label) => {
                const lines = [];
                let currentLine = "";
                label.split(/\s+/).forEach((word) => {
                    if (
                        currentLine
                        && `${currentLine} ${word}`.length > maxLabelCharacters
                    ) {
                        lines.push(currentLine);
                        currentLine = word;
                    } else {
                        currentLine = currentLine
                            ? `${currentLine} ${word}`
                            : word;
                    }
                });
                if (currentLine) {
                    lines.push(currentLine);
                }
                return lines;
            };
            const backgroundColor = isPie
                ? labels.map((_, index) => pieColors[index % pieColors.length])
                : lineColor;
            const datasetLabel = comparisonLabel || `Number of ${entityLabel}`;
            const tooltipLabel = (item) => {
                const label = isComparison
                    ? `${comparisonLabel}: ${item.formattedValue}`
                    : `${item.formattedValue} ${entityLabel}`;
                if (!isPie) {
                    return label;
                }

                const values = item.chart.data.datasets[item.datasetIndex].data;
                const total = values.reduce(
                    (sum, value) => sum + Number(value),
                    0
                );
                const percentage = total
                    ? Number(item.raw) / total * 100
                    : 0;
                return `${label} (${percentage.toFixed(1)}%)`;
            };
            const handleChartClick = (_event, activeElements) => {
                const pointIndex = activeElements[0]?.index;
                if (pointIndex === undefined) {
                    return;
                }

                const selectedLabel = labels[pointIndex];
                table.dispatchEvent(new CustomEvent("relac:chart-filter", {
                    detail: isComparison
                        ? {
                            row: comparisonRows[pointIndex],
                            label: selectedLabel
                        }
                        : {
                            dimension,
                            value: selectedLabel,
                            label: `${dimensionLabel}: ${selectedLabel}`
                        }
                }));
            };
            const scales = isPie ? {} : {
                x: {
                    beginAtZero: isComparison,
                    ticks: {
                        color: mutedColor,
                        maxRotation: 0,
                        autoSkip: !isComparison,
                        precision: isComparison ? 0 : undefined
                    },
                    title: {
                        display: true,
                        text: isComparison ? comparisonLabel : dimensionLabel,
                        color: mutedColor
                    },
                    grid: { display: isComparison, color: `${mutedColor}33` }
                },
                y: isComparison ? {
                    ticks: {
                        color: mutedColor,
                        autoSkip: false,
                        font: { size: canvas.clientWidth < 480 ? 10 : 12 },
                        callback: (_value, index) => wrapLabel(labels[index] || "")
                    },
                    grid: { display: false }
                } : {
                    beginAtZero: true,
                    ticks: { color: mutedColor, precision: 0 },
                    title: {
                        display: true,
                        text: `Number of ${entityLabel}`,
                        color: mutedColor
                    },
                    grid: { color: `${mutedColor}33` }
                }
            };

            canvas.setAttribute(
                "aria-label",
                isComparison
                    ? `${comparisonLabel} for each ${entityLabel}, shown as a ${chartType} chart`
                    : `Number of ${entityLabel} by ${dimensionLabel.toLowerCase()}, shown as a ${chartType} chart`
            );
            chartTitle.textContent = comparisonLabel
                || chartTitle.dataset.defaultTitle;
            dimensionPrompt.textContent = isComparison
                ? "Measure"
                : "Break down by";
            if (
                chart
                && (renderedType !== chartType || renderedComparison !== isComparison)
            ) {
                chart.destroy();
                chart = undefined;
            }
            if (!chartPanel.open && !chart) {
                return;
            }
            canvas.hidden = false;
            emptyState.hidden = true;
            chartWrap.classList.toggle(
                "entity-distribution-chart-wrap--comparison",
                isComparison && !isPie
            );
            const maxLabelLines = Math.max(
                1,
                ...labels.map((label) => wrapLabel(label).length)
            );
            const comparisonRowHeight = Math.max(30, maxLabelLines * 18 + 10);
            canvasWrap.style.height = isComparison && !isPie
                ? `${Math.max(240, labels.length * comparisonRowHeight)}px`
                : "";

            if (chart) {
                chart.data.labels = labels;
                chart.data.datasets[0].data = values;
                chart.data.datasets[0].label = datasetLabel;
                chart.data.datasets[0].barThickness = isComparison && !isPie
                    ? 24
                    : undefined;
                chart.data.datasets[0].backgroundColor = backgroundColor;
                chart.data.datasets[0].borderColor = isPie ? pageColor : lineColor;
                chart.options.indexAxis = isComparison && !isPie ? "y" : "x";
                chart.options.scales = scales;
                chart.options.onClick = handleChartClick;
                chart.options.plugins.legend.display = isPie;
                chart.options.plugins.tooltip.callbacks.label = tooltipLabel;
                chart.update();
                return;
            }

            chart = new Chart(canvas.getContext("2d"), {
                type: chartType,
                data: {
                    labels,
                    datasets: [{
                        label: datasetLabel,
                        data: values,
                        backgroundColor,
                        borderColor: isPie ? pageColor : lineColor,
                        borderWidth: 2,
                        barThickness: isComparison && !isPie ? 24 : undefined
                    }]
                },
                options: {
                    indexAxis: isComparison && !isPie ? "y" : "x",
                    onClick: handleChartClick,
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: isPie,
                            position: "bottom",
                            labels: { color: mutedColor }
                        },
                        tooltip: {
                            callbacks: { label: tooltipLabel }
                        }
                    },
                    scales
                }
            });
            renderedType = chartType;
            renderedComparison = isComparison;
        };

        table.addEventListener("relac:rows-updated", updateChart);
        table.addEventListener("relac:chart-filter-changed", (event) => {
            const activeFilter = event.detail;
            clearFilterButton.hidden = !activeFilter;
            clearFilterButton.textContent = activeFilter
                ? `Clear chart filter: ${activeFilter.label}`
                : "Clear chart filter";
        });
        clearFilterButton.addEventListener("click", () => {
            table.dispatchEvent(new CustomEvent("relac:chart-filter", {
                detail: { clear: true }
            }));
        });
        chartPanel.addEventListener("toggle", () => {
            if (chartPanel.open) {
                updateChart();
                requestAnimationFrame(() => chart?.resize());
            }
        });
        typeSelect.addEventListener("change", updateChart);
        dimensionSelect.addEventListener("change", updateChart);
        updateChart();
    });
})();