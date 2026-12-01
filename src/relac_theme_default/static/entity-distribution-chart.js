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
        const typeSelect = document.getElementById(`${canvas.id}-type`);
        const dimensionSelect = document.getElementById(`${canvas.id}-dimension`);
        const emptyState = document.getElementById(`${canvas.id}-empty`);
        if (!table || !chartPanel || !typeSelect || !dimensionSelect || !emptyState) {
            return;
        }

        let chart;
        let renderedType;

        const updateChart = () => {
            const counts = new Map();
            const dimension = dimensionSelect.value;
            table.querySelectorAll("tbody tr").forEach((row) => {
                if (row.hidden) {
                    return;
                }

                const valuesByDimension = JSON.parse(row.dataset.chartValues || "{}");
                const values = valuesByDimension[dimension];
                const valuesForRow = Array.isArray(values) && values.length > 0
                    ? new Set(values.map(String).filter(Boolean))
                    : new Set(["Unspecified"]);
                valuesForRow.forEach((value) => {
                    counts.set(value, (counts.get(value) ?? 0) + 1);
                });
            });

            if (counts.size === 0) {
                chart?.destroy();
                chart = undefined;
                renderedType = undefined;
                canvas.hidden = true;
                emptyState.hidden = false;
                return;
            }

            const labels = Array.from(counts.keys()).sort((left, right) =>
                left.localeCompare(right, undefined, { numeric: true })
            );
            const values = labels.map((label) => counts.get(label));
            const chartType = typeSelect.value;
            const isPie = chartType === "pie";
            const dimensionLabel = dimensionSelect.selectedOptions[0].textContent.toLowerCase();
            const entityLabel = canvas.dataset.distributionEntity;
            const backgroundColor = isPie
                ? labels.map((_, index) => pieColors[index % pieColors.length])
                : lineColor;
            const tooltipLabel = (item) => `${item.formattedValue} ${entityLabel}`;

            canvas.setAttribute(
                "aria-label",
                `Number of ${entityLabel} by ${dimensionLabel}, shown as a ${chartType} chart`
            );
            if (chart && renderedType !== chartType) {
                chart.destroy();
                chart = undefined;
            }
            if (!chartPanel.open && !chart) {
                return;
            }
            canvas.hidden = false;
            emptyState.hidden = true;

            if (chart) {
                chart.data.labels = labels;
                chart.data.datasets[0].data = values;
                chart.data.datasets[0].backgroundColor = backgroundColor;
                chart.data.datasets[0].borderColor = isPie ? pageColor : lineColor;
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
                        label: `Number of ${entityLabel}`,
                        data: values,
                        backgroundColor,
                        borderColor: isPie ? pageColor : lineColor,
                        borderWidth: 2
                    }]
                },
                options: {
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
                    scales: isPie ? {} : {
                        x: {
                            ticks: { color: mutedColor, maxRotation: 0, autoSkip: true },
                            grid: { display: false }
                        },
                        y: {
                            beginAtZero: true,
                            ticks: { color: mutedColor, precision: 0 },
                            grid: { color: `${mutedColor}33` }
                        }
                    }
                }
            });
            renderedType = chartType;
        };

        table.addEventListener("relac:rows-updated", updateChart);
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