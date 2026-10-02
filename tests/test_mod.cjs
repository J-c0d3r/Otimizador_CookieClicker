/* Run the real mod against a frozen fake game, never the user's game. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../mod/cookie_clicker_optimizer/main.js"), "utf8");
const info = JSON.parse(fs.readFileSync(path.join(__dirname, "../mod/cookie_clicker_optimizer/info.txt"), "utf8"));

function harness(version = 2.053, withBridge = true, options = {}) {
    let now = Date.now();
    let multiplier = 2;
    let pendingRecalculation = Boolean(options.pendingRecalculation);
    const sent = [];
    const hooks = [];
    const errors = [];
    const building = Object.freeze({
        id: 0, name: "Cursor", dname: "Cursor", amount: 3, basePrice: 15,
        bought: 3, storedCps: 2, storedTotalCps: 6, ...options.building,
        getPrice() { return 17; }
    });
    const upgrade = Object.freeze({
        id: 5, name: "Test upgrade", dname: "Melhoria", basePrice: 500,
        getPrice() { return 456; }, pool: "cookie"
    });
    const game = Object.freeze({
        version, ready: true, cookies: 100.5, cookiesEarned: options.cookiesEarned ?? 100,
        get globalCpsMult() { return multiplier; },
        get cookiesPs() { return 6 * multiplier; }, OnAscend: 0,
        get recalculateGains() { return pendingRecalculation; },
        ObjectsById: Object.freeze([building]), UpgradesInStore: Object.freeze([upgrade]),
        registerMod(id, mod) { assert.equal(id, info.ID); mod.init(); },
        registerHook(name, callback) { assert.equal(name, "logic"); hooks.push(callback); },
        buy() { throw new Error("Purchases forbidden"); },
        CalculateGains() { throw new Error("Recalculation forbidden"); }
    });
    vm.runInNewContext(source, {
        Game: game,
        window: withBridge ? { api: { send(channel, message) {
            assert.equal(channel, "toMain");
            sent.push(message);
        } } } : {},
        Date: { now: () => now }, console: { error: (...args) => errors.push(args) }
    });
    return { sent, hooks, errors, advance(ms) { now += ms; },
        setMultiplier(value) { multiplier = value; },
        finishRecalculation() { pendingRecalculation = false; } };
}

const run = harness();
assert.equal(run.sent.length, 1);
assert.equal(run.sent[0].id, "log to file");
assert.equal(run.sent[0].list[0][0], "CookieClickerOptimizer");
const snapshot = JSON.parse(run.sent[0].list[0][1]);
assert.equal(snapshot.buildings[0].next_price, 17);
assert.equal(snapshot.upgrades[0].price, 456);
assert.equal(snapshot.cookies, 100.5);
assert.equal(snapshot.cps, 12);
assert.equal(snapshot.schema_version, 2);
assert.equal(snapshot.buildings[0].current_cps_per_unit, (6 / 3) * 2);
assert.equal(snapshot.buildings[0].current_total_cps, 12);
assert.equal(snapshot.buildings[0].unlocked, true);
run.hooks[0]();
assert.equal(run.sent.length, 1, "must throttle file writes");
run.advance(999);
run.hooks[0]();
assert.equal(run.sent.length, 1, "must not export before one second");
run.advance(1);
run.hooks[0]();
assert.equal(run.sent.length, 2);
run.setMultiplier(14); // A changed global buff must reach the next export.
run.advance(1000);
run.hooks[0]();
assert.equal(JSON.parse(run.sent[2].list[0][1]).buildings[0].current_cps_per_unit, 28);
assert.equal(run.errors.length, 0, "must not mutate frozen game data");
const unowned = harness(2.053, true, {building: {amount: 0, bought: 0, storedTotalCps: 0}});
const unownedData = JSON.parse(unowned.sent[0].list[0][1]).buildings[0];
assert.equal(unownedData.current_cps_per_unit, 4, "unowned buildings must not divide by zero");
assert.equal(unownedData.current_total_cps, 0);
assert.equal(unownedData.unlocked, true);
const locked = harness(2.053, true, {cookiesEarned: 0, building: {bought: 0}});
assert.equal(JSON.parse(locked.sent[0].list[0][1]).buildings[0].unlocked, false);
const boughtBefore = harness(2.053, true, {cookiesEarned: 0});
assert.equal(JSON.parse(boughtBefore.sent[0].list[0][1]).buildings[0].unlocked, true);
const pending = harness(2.053, true, {pendingRecalculation: true});
assert.equal(pending.sent.length, 0, "must wait for coherent game caches");
pending.finishRecalculation();
pending.hooks[0]();
assert.equal(pending.sent.length, 1);
for (const incompatible of [harness(2.052), harness(2.053, false)]) {
    assert.equal(incompatible.sent.length, 0);
    assert.equal(incompatible.hooks.length, 0);
    assert.equal(incompatible.errors.length, 1);
}
if (process.argv.includes("--snapshot")) process.stdout.write(JSON.stringify(snapshot));
else console.log("Mod OK: coleta, CPS do tooltip, buffs, quantidade zero, desbloqueio, caches, intervalo e ausência de mutações.");
