(() => {
    const table = document.querySelector("#reading-sessions-table");
    const canvas = document.querySelector("#reading-sessions-chart");
    const emptyState = document.querySelector("#reading-sessions-chart-empty");
    const periodSelect = document.querySelector("#reading-sessions-chart-period");
    const cumulativeToggle = document.querySelector("#reading-sessions-chart-cumulative");
    if (!table || !canvas || !emptyState || !periodSelect || !cumulativeToggle || typeof Chart === "undefined") {
        return;
    }

    const context = canvas.getContext("2d");
    const mutedColor = getComputedStyle(document.documentElement)
        .getPropertyValue("--muted").trim();
    const lineColor = getComputedStyle(document.documentElement)
        .getPropertyValue("--focus").trim();
    let chart;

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

    const updateChart = () => {
        const period = periodSelect.value;
        const isCumulative = cumulativeToggle.checked;
        const worksByPeriod = new Map();
        table.querySelectorAll("tbody tr").forEach((row) => {
            const chartData = row.querySelector("[data-chart-state]");
            if (row.hidden || !chartData || chartData.dataset.chartState !== "finished") {
                return;
            }

            const workId = chartData.dataset.chartWork;
            const endDate = chartData.dataset.chartEndDate;
            if (!workId || !/^\d{4}-\d{2}-\d{2}$/.test(endDate)) {
                return;
            }

            const periodStart = getPeriodStart(new Date(`${endDate}T00:00:00Z`), period);
            const periodKey = periodStart.toISOString().slice(0, 10);
            if (!worksByPeriod.has(periodKey)) {
                worksByPeriod.set(periodKey, new Set());
            }
            worksByPeriod.get(periodKey).add(workId);
        });

        if (worksByPeriod.size === 0) {
            chart?.destroy();
            chart = undefined;
            canvas.hidden = true;
            emptyState.hidden = false;
            return;
        }

        const periodKeys = Array.from(worksByPeriod.keys()).sort();
        const firstPeriod = new Date(`${periodKeys[0]}T00:00:00Z`);
        const lastPeriod = new Date(`${periodKeys[periodKeys.length - 1]}T00:00:00Z`);
        const labels = [];
        const values = [];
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

        const periodLabel = periodSelect.selectedOptions[0].textContent.toLowerCase();
        const dataLabel = isCumulative ? "Total works read" : "Works read in period";
        canvas.setAttribute(
            "aria-label",
            isCumulative
                ? `Cumulative number of works read through each ${periodLabel}`
                : `Number of works read per ${periodLabel}`
        );

        canvas.hidden = false;
        emptyState.hidden = true;
        if (chart) {
            chart.data.labels = labels;
            chart.data.datasets[0].data = values;
            chart.data.datasets[0].label = dataLabel;
            chart.options.plugins.tooltip.callbacks.label = (item) =>
                isCumulative
                    ? `${item.formattedValue} total works read`
                    : `${item.formattedValue} works read`;
            chart.update();
            return;
        }

        chart = new Chart(context, {
            type: "line",
            data: {
                labels,
                datasets: [{
                    label: dataLabel,
                    data: values,
                    borderColor: lineColor,
                    backgroundColor: lineColor,
                    borderWidth: 2,
                    pointRadius: 3,
                    pointHoverRadius: 5,
                    tension: 0.25
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    intersect: false,
                    mode: "index"
                },
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: (item) => isCumulative
                                ? `${item.formattedValue} total works read`
                                : `${item.formattedValue} works read`
                        }
                    }
                },
                scales: {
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
    };

    table.addEventListener("relac:rows-updated", updateChart);
    periodSelect.addEventListener("change", updateChart);
    cumulativeToggle.addEventListener("change", updateChart);
    updateChart();
})();
