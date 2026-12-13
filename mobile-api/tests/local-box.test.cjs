const { readFileSync } = require("node:fs");
const { resolve } = require("node:path");
const { runInNewContext } = require("node:vm");
const test = require("node:test");
const assert = require("node:assert/strict");
const ts = require("typescript");
const context = { exports: {}, URL };
runInNewContext(ts.transpileModule(readFileSync(resolve(__dirname, "../services/local-box-protocol.ts"), "utf8"),
  { compilerOptions: { module: ts.ModuleKind.CommonJS } }).outputText, context);
const { localEndpoint, discoveryCandidates, parseNearbyBox } = context.exports;

test("local discovery and credentials stay restricted to local endpoints", () => {
  assert.equal(localEndpoint("192.168.0.2"), "http://192.168.0.2:8080");
  assert.equal(localEndpoint("adelonix.local"), "http://adelonix.local:8080");
  for (const address of ["https://192.168.0.2", "example.com", "127.0.0.1", "169.254.169.254", "172.32.0.1", "http://user:secret@192.168.0.2", "192.168.0.2/api", "192.168.0.2?token=secret"]) {
    assert.throws(() => localEndpoint(address));
  }
  const candidates = discoveryCandidates("192.168.0.6", ["192.168.0.2"]);
  assert.equal(candidates[0], "http://192.168.0.2:8080");
  assert.ok(!candidates.includes("http://192.168.0.6:8080"));
  assert.equal(candidates.length, 254);
  assert.equal(discoveryCandidates("8.8.8.8").length, 1);
});

test("unrelated servers are rejected and discovery does not retain secrets", () => {
  assert.equal(parseNearbyBox({ deviceId: "random" }, "192.168.0.2"), null);
  const box = parseNearbyBox({ protocol: "adheronix.medibox.local", version: 1, deviceId: "BOX-1",
    motorReady: true, capabilities: { manual: true, follow: true }, token: "secret", weightG: 10 }, "192.168.0.2");
  assert.equal(box.deviceId, "BOX-1");
  assert.equal(box.capabilities.follow, true);
  assert.equal(box.token, undefined);
  assert.equal(box.weightG, undefined);
});

function service(fetch) {
  const saved = new Map();
  const instance = { exports: {}, URL, AbortController, setTimeout, clearTimeout, fetch,
    require(name) {
      if (name === "expo-network") return { getIpAddressAsync: async () => "192.168.0.6" };
      if (name === "./local-box-protocol") return context.exports;
      if (name === "./storage") return {
        getItemAsync: async (key) => saved.get(key),
        setItemAsync: async (key, value) => saved.set(key, value),
        deleteItemAsync: async (key) => saved.delete(key),
      };
      throw new Error("Unexpected dependency: " + name);
    },
  };
  runInNewContext(ts.transpileModule(readFileSync(resolve(__dirname, "../services/local-box.service.ts"), "utf8"),
    { compilerOptions: { module: ts.ModuleKind.CommonJS } }).outputText, instance);
  return instance.exports.localBoxService;
}

test("native pairing stores a local token per owner and never uses cloud authorization", async () => {
  const calls = [];
  const token = "private-local-session-token-for-test";
  const api = service(async (url, options) => {
    calls.push({ url, options });
    return { ok: true, text: async () => JSON.stringify(url.endsWith("/api/pair") ? { token, deviceId: "BOX-1" } : { motorReady: true }) };
  });
  const box = parseNearbyBox({ protocol: "adheronix.medibox.local", version: 1, deviceId: "BOX-1" }, "192.168.0.2");
  const binding = await api.pair(box, "123456", "patient-one");
  assert.equal(calls[0].options.headers.Authorization, undefined);
  assert.equal(JSON.parse(calls[0].options.body).client, "mobile");
  assert.equal((await api.restore("patient-one")).token, token);
  assert.equal(await api.restore("patient-two"), null);
  await api.state(binding);
  assert.equal(calls[1].options.headers.Authorization, "Bearer " + token);
  assert.equal(calls[1].url, "http://192.168.0.2:8080/api/state");
  assert.equal(calls[1].options.redirect, "error");
  await api.forget("patient-one");
  assert.equal(await api.restore("patient-one"), null);
});

test("revoked pairing and invalid tag data are surfaced before control", async () => {
  let rejected = true;
  const api = service(async () => ({ ok: !rejected, text: async () => JSON.stringify(rejected ? { error: "Enter the pairing code" } : { dictionary: "DICT_4X4_50", cells: [[1]] }) }));
  const binding = { endpoint: "192.168.0.2", token: "local" };
  await assert.rejects(() => api.state(binding), /pairing code/);
  rejected = false;
  await assert.rejects(() => api.target(binding), /tracking target/);
  assert.throws(() => api.action(binding, "calibrate"), /Unsupported/);
});
