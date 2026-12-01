(() => {
    const canvases = document.querySelectorAll(
        "canvas[data-reading-sessions-table]"
    );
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

    const getPeriodStart = (date, period) => {
        const periodStart = new Date(date);
        if (period === "week") {
            const daysSinceMonday = (periodStart.getUTCDay() + 6) % 7;
            periodStart.setUTCDate(periodStart.getUTCDate() - daysSinceMonday);
        } else if (period === "month") {
            periodStart.setUTCDate(1);
        } else if (period === "year") {
            periodStart.setUTCMonth(0, 1);
        }
        return periodStart;
    };

    const incrementPeriod = (date, period) => {
        const next = new Date(date);
        if (period === "day") {
            next.setUTCDate(next.getUTCDate() + 1);
        } else if (period === "week") {
            next.setUTCDate(next.getUTCDate() + 7);
        } else if (period === "month") {
            next.setUTCMonth(next.getUTCMonth() + 1);
        } else {
            next.setUTCFullYear(next.getUTCFullYear() + 1);
        }
        return next;
    };

    const getFormatter = (period) => {
        const options = period === "year"
            ? { year: "numeric" }
            : period === "month"
                ? { month: "short", year: "numeric" }
                : { month: "short", day: "numeric", year: "numeric" };
        return new Intl.DateTimeFormat(undefined, { ...options, timeZone: "UTC" });
    };

    canvases.forEach((canvas) => {
        const table = document.getElementById(
            canvas.dataset.readingSessionsTable
        );
        const chartPanel = canvas.closest(".reading-sessions-chart-card");
        const emptyState = document.getElementById(`${canvas.id}-empty`);
        const periodSelect = document.getElementById(`${canvas.id}-period`);
        const periodControl = document.getElementById(
            `${canvas.id}-period-control`
        );
        const chartTypeSelect = document.getElementById(`${canvas.id}-type`);
        const breakdownControl = document.getElementById(
            `${canvas.id}-breakdown-control`
        );
        const breakdownSelect = document.getElementById(
            `${canvas.id}-breakdown`
        );
        const cumulativeToggle = document.getElementById(
            `${canvas.id}-cumulative`
        );
        if (
            !table || !chartPanel || !emptyState || !periodSelect || !periodControl
            || !chartTypeSelect || !breakdownControl || !breakdownSelect
            || !cumulativeToggle
        ) {
            return;
        }

        const context = canvas.getContext("2d");
        let chart;
        let renderedChartType;

    const updateChart = () => {
        const period = periodSelect.value;
        const chartType = chartTypeSelect.value;
        const isPie = chartType === "pie";
        const breakdownKey = breakdownSelect.value;
        const isBreakdownChart = chartType !== "line" && breakdownKey !== "period";
        const breakdownLabel = breakdownSelect.selectedOptions[0].textContent.toLowerCase();
        const isCumulative = cumulativeToggle.checked && !isPie && !isBreakdownChart;
        breakdownControl.hidden = chartType === "line";
        periodControl.hidden = isBreakdownChart;
        cumulativeToggle.disabled = isPie || isBreakdownChart;
        const worksByPeriod = new Map();
        const worksByBreakdown = new Map();
        table.querySelectorAll("tbody tr").forEach((row) => {
            const chartData = row.querySelector("[data-chart-state]");
            if (row.hidden || !chartData || chartData.dataset.chartState !== "finished") {
                return;
            }

            const workId = chartData.dataset.chartWork;
            if (!workId) {
                return;
            }

            if (isBreakdownChart) {
                const breakdowns = JSON.parse(chartData.dataset.chartBreakdowns || "{}");
                const values = breakdowns[breakdownKey] || ["Unspecified"];
                for (const value of new Set(values)) {
                    if (!worksByBreakdown.has(value)) {
                        worksByBreakdown.set(value, new Set());
                    }
                    worksByBreakdown.get(value).add(workId);
                }
            }

            const endDate = chartData.dataset.chartEndDate;
            if (!/^\d{4}-\d{2}-\d{2}$/.test(endDate)) {
                return;
            }

            const periodStart = getPeriodStart(new Date(`${endDate}T00:00:00Z`), period);
            const periodKey = periodStart.toISOString().slice(0, 10);
            if (!worksByPeriod.has(periodKey)) {
                worksByPeriod.set(periodKey, new Set());
            }
            worksByPeriod.get(periodKey).add(workId);
        });

        if (isBreakdownChart ? worksByBreakdown.size === 0 : worksByPeriod.size === 0) {
            chart?.destroy();
            chart = undefined;
            canvas.hidden = true;
            emptyState.hidden = false;
            return;
        }

        let labels;
        let values;
        let dataLabel;
        if (isBreakdownChart) {
            labels = Array.from(worksByBreakdown.keys()).sort();
            values = labels.map((value) => worksByBreakdown.get(value).size);
            dataLabel = `Works by ${breakdownLabel}`;
        } else {
            const periodKeys = Array.from(worksByPeriod.keys()).sort();
            const firstPeriod = new Date(`${periodKeys[0]}T00:00:00Z`);
            const lastPeriod = new Date(`${periodKeys[periodKeys.length - 1]}T00:00:00Z`);
            labels = [];
            values = [];
            const formatter = getFormatter(period);
            let totalWorksRead = 0;
            for (let cursor = firstPeriod;
                cursor <= lastPeriod;
                cursor = incrementPeriod(cursor, period)) {
                const periodKey = cursor.toISOString().slice(0, 10);
                const periodCount = worksByPeriod.get(periodKey)?.size ?? 0;
                labels.push(formatter.format(cursor));
                totalWorksRead += periodCount;
                values.push(isCumulative ? totalWorksRead : periodCount);
            }
            dataLabel = isCumulative ? "Total works read" : "Works read in period";
        }

        const periodLabel = periodSelect.selectedOptions[0].textContent.toLowerCase();
        const chartAriaLabel = isBreakdownChart
            ? `Number of completed works by ${breakdownLabel}, shown as a ${isPie ? "pie" : "bar"} chart`
            : isPie
                ? `Number of works read per ${periodLabel}, shown as a pie chart`
                : isCumulative
                    ? `Cumulative number of works read through each ${periodLabel}`
                    : `Number of works read per ${periodLabel}`;
        canvas.setAttribute(
            "aria-label",
            chartAriaLabel
        );
        if (chart && renderedChartType !== chartType) {
            chart.destroy();
            chart = undefined;
        }
        if (!chartPanel.open && !chart) {
            return;
        }
        const backgroundColor = isPie
            ? labels.map((_, index) => pieColors[index % pieColors.length])
            : lineColor;
        const tooltipLabel = (item) => isBreakdownChart
            ? `${item.formattedValue} works: ${item.label}`
            : isCumulative
                ? `${item.formattedValue} total works read`
                : `${item.formattedValue} works read`;

        canvas.hidden = false;
        emptyState.hidden = true;
        if (chart) {
            chart.data.labels = labels;
            chart.data.datasets[0].data = values;
            chart.data.datasets[0].label = dataLabel;
            chart.data.datasets[0].backgroundColor = backgroundColor;
            chart.data.datasets[0].borderColor = isPie ? pageColor : lineColor;
            chart.options.plugins.tooltip.callbacks.label = tooltipLabel;
            chart.update();
            return;
        }

        chart = new Chart(context, {
            type: chartType,
            data: {
                labels,
                datasets: [{
                    label: dataLabel,
                    data: values,
                    borderColor: isPie ? pageColor : lineColor,
                    backgroundColor,
                    borderWidth: 2,
                    pointRadius: chartType === "line" ? 3 : 0,
                    pointHoverRadius: chartType === "line" ? 5 : 0,
                    tension: chartType === "line" ? 0.25 : 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: isPie ? { intersect: true } : {
                    intersect: false,
                    mode: "index"
                },
                plugins: {
                    legend: {
                        display: isPie,
                        position: "bottom",
                        labels: { color: mutedColor }
                    },
                    tooltip: {
                        callbacks: {
                            label: tooltipLabel
                        }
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
        renderedChartType = chartType;
    };

    table.addEventListener("relac:rows-updated", updateChart);
    chartPanel.addEventListener("toggle", () => {
        if (chartPanel.open) {
            updateChart();
            requestAnimationFrame(() => chart?.resize());
        }
    });
    periodSelect.addEventListener("change", updateChart);
    chartTypeSelect.addEventListener("change", updateChart);
    breakdownSelect.addEventListener("change", updateChart);
    cumulativeToggle.addEventListener("change", updateChart);
    updateChart();
    });
})();
