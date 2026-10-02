/* Read-only data collector for Cookie Clicker Steam 2.053. */
(function () {
    "use strict";

    const MOD_ID = "cookie clicker optimizer";
    const FILE_NAME = "CookieClickerOptimizer"; // Native bridge appends .txt.
    const INTERVAL_MS = 1000;
    let lastExport = 0;
    let errorReported = false;

    function collectSnapshot() {
        return {
            schema_version: 2,
            game_version: String(Game.version),
            exported_at_ms: Date.now(),
            cookies: Game.cookies,
            cps: Game.cookiesPs,
            on_ascend: Boolean(Game.OnAscend || Game.AscendTimer),
            buildings: Game.ObjectsById.map(function (building) {
                return {
                    id: building.id,
                    name: building.name,
                    display_name: building.dname || building.name,
                    amount: building.amount,
                    next_price: building.getPrice(),
                    // Same unlock rule used by the vanilla store (not affordability).
                    unlocked: Game.cookiesEarned >= building.basePrice || building.bought > 0,
                    // Match the tooltip exactly when owned; avoid 0/0 when unowned.
                    current_cps_per_unit: (building.amount > 0
                        ? building.storedTotalCps / building.amount
                        : building.storedCps) * Game.globalCpsMult,
                    current_total_cps: building.storedTotalCps * Game.globalCpsMult
                };
            }),
            upgrades: Game.UpgradesInStore.map(function (upgrade) {
                return {
                    id: upgrade.id,
                    name: upgrade.name,
                    display_name: upgrade.dname || upgrade.name,
                    price: upgrade.getPrice(),
                    pool: upgrade.pool || ""
                };
            })
        };
    }

    function exportSnapshot() {
        // Wait for the game to recalculate its own caches; never recalculate ourselves.
        if (!Game.ready || Game.recalculateGains) return;
        const now = Date.now();
        if (now >= lastExport && now - lastExport < INTERVAL_MS) return;
        lastExport = now;
        try {
            // Send only data through the existing preload bridge; no Node access needed.
            window.api.send("toMain", {
                id: "log to file",
                list: [[FILE_NAME, JSON.stringify(collectSnapshot())]]
            });
            errorReported = false;
        } catch (error) {
            if (!errorReported) console.error("Cookie Clicker Optimizer: export failed", error);
            errorReported = true;
        }
    }

    Game.registerMod(MOD_ID, {
        init: function () {
            if (String(Game.version) !== "2.053" || !window.api ||
                typeof window.api.send !== "function") {
                console.error("Cookie Clicker Optimizer requires Steam 2.053 and its file bridge.");
                return;
            }
            Game.registerHook("logic", exportSnapshot);
            exportSnapshot();
        }
    });
}());
