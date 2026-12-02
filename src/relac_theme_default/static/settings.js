(() => {
    const list = document.querySelector(".settings-list");
    const status = document.querySelector(".settings-status");
    const clearAllButton = document.querySelector(".settings-clear-all");

    if (!list || !status || !clearAllButton) {
        return;
    }

    const isRelacSetting = (key) => (
        key === "relac-theme"
        || key === "relac-literary-analysis-full-width"
        || key.startsWith("relac-read-page:")
        || /^relac\.(order|widths|columns)\./.test(key)
    );

    const settingLabel = (key) => {
        if (key === "relac-theme") {
            return "Color theme";
        }
        if (key === "relac-literary-analysis-full-width") {
            return "Analysis text width";
        }
        if (key.startsWith("relac-read-page:")) {
            return "Analysis reading status";
        }
        if (key.startsWith("relac.order.")) {
            return "Table column order";
        }
        if (key.startsWith("relac.widths.")) {
            return "Table column widths";
        }
        if (key.startsWith("relac.columns.")) {
            return "Hidden table columns";
        }
        return "Saved preference";
    };

    const resetTheme = () => {
        document.documentElement.classList.remove("light");
        document.documentElement.classList.add("dark");
    };

    const renderSettings = () => {
        let keys;
        try {
            keys = Object.keys(localStorage)
                .filter(isRelacSetting)
                .sort((left, right) => left.localeCompare(right));
        } catch {
            status.textContent = "Saved settings are unavailable in this browser.";
            clearAllButton.disabled = true;
            return [];
        }

        list.replaceChildren();
        clearAllButton.disabled = keys.length === 0;

        if (keys.length === 0) {
            const emptyMessage = document.createElement("li");
            emptyMessage.className = "settings-empty";
            emptyMessage.textContent = "No saved settings.";
            list.append(emptyMessage);
            return keys;
        }

        for (const key of keys) {
            const item = document.createElement("li");
            item.className = "settings-item";

            const details = document.createElement("div");
            details.className = "settings-item-details";

            const title = document.createElement("h3");
            title.textContent = settingLabel(key);

            const keyText = document.createElement("code");
            keyText.className = "settings-key";
            keyText.textContent = key;

            const valueText = document.createElement("pre");
            valueText.className = "settings-value";
            const valueCode = document.createElement("code");
            try {
                valueCode.textContent = localStorage.getItem(key) ?? "";
            } catch {
                valueCode.textContent = "Value unavailable";
            }
            valueText.append(valueCode);

            const removeButton = document.createElement("button");
            removeButton.className = "settings-remove";
            removeButton.type = "button";
            removeButton.textContent = "Remove";
            removeButton.setAttribute("aria-label", `Remove ${key}`);
            removeButton.addEventListener("click", () => {
                try {
                    localStorage.removeItem(key);
                } catch {
                    status.textContent = `Could not remove ${key}.`;
                    return;
                }

                if (key === "relac-theme") {
                    resetTheme();
                }
                status.textContent = `Removed ${key}.`;
                settingKeys = renderSettings();
            });

            details.append(title, keyText, valueText);
            item.append(details, removeButton);
            list.append(item);
        }

        return keys;
    };

    let settingKeys = renderSettings();
    clearAllButton.addEventListener("click", () => {
        try {
            for (const key of settingKeys) {
                localStorage.removeItem(key);
            }
        } catch {
            status.textContent = "Could not clear all saved settings.";
            settingKeys = renderSettings();
            return;
        }

        if (settingKeys.includes("relac-theme")) {
            resetTheme();
        }
        status.textContent = "Cleared all saved settings.";
        settingKeys = renderSettings();
    });
})();
