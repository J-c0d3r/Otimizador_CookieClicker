/* Run the real mod against a frozen fake game, never the user's game. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../mod/cookie_clicker_optimizer/main.js"), "utf8");
const info = JSON.parse(fs.readFileSync(path.join(__dirname, "../mod/cookie_clicker_optimizer/info.txt"), "utf8"));

function harness(version = 2.053, withBridge = true) {
    let now = Date.now();
    const sent = [];
    const hooks = [];
    const errors = [];
    const building = Object.freeze({
        id: 0, name: "Cursor", dname: "Cursor", amount: 3, basePrice: 15,
        getPrice() { return 17; }
    });
    const upgrade = Object.freeze({
        id: 5, name: "Test upgrade", dname: "Melhoria", basePrice: 500,
        getPrice() { return 456; }, pool: "cookie"
    });
    const game = Object.freeze({
        version, ready: true, cookies: 100.5, cookiesPs: 4.5, OnAscend: 0,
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
    return { sent, hooks, errors, advance(ms) { now += ms; } };
}

const run = harness();
assert.equal(run.sent.length, 1);
assert.equal(run.sent[0].id, "log to file");
assert.equal(run.sent[0].list[0][0], "CookieClickerOptimizer");
const snapshot = JSON.parse(run.sent[0].list[0][1]);
assert.equal(snapshot.buildings[0].next_price, 17);
assert.equal(snapshot.upgrades[0].price, 456);
assert.equal(snapshot.cookies, 100.5);
assert.equal(snapshot.cps, 4.5);
run.hooks[0]();
assert.equal(run.sent.length, 1, "must throttle file writes");
run.advance(2000);
run.hooks[0]();
assert.equal(run.sent.length, 2);
assert.equal(run.errors.length, 0, "must not mutate frozen game data");
for (const incompatible of [harness(2.052), harness(2.053, false)]) {
    assert.equal(incompatible.sent.length, 0);
    assert.equal(incompatible.hooks.length, 0);
    assert.equal(incompatible.errors.length, 1);
}
if (process.argv.includes("--snapshot")) process.stdout.write(JSON.stringify(snapshot));
else console.log("Mod OK: coleta, ponte, preços dinâmicos, intervalo, compatibilidade e ausência de mutações.");
