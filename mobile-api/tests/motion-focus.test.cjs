const { readFileSync } = require("node:fs");
const { resolve } = require("node:path");
const { runInNewContext } = require("node:vm");
const test = require("node:test");
const assert = require("node:assert/strict");
const ts = require("typescript");

const compiled = ts.transpileModule(
  readFileSync(resolve(__dirname, "../hooks/use-motion-allowed.ts"), "utf8"),
  { compilerOptions: { module: ts.ModuleKind.CommonJS } },
).outputText;

function renderHook(navigation) {
  let store;
  const navigationContext = {};
  const context = {
    exports: {},
    require(name) {
      if (name === "expo-router/react-navigation")
        return { NavigationContext: navigationContext };
      if (name === "react-native")
        return { AppState: { currentState: "active" } };
      if (name === "react")
        return {
          useContext(value) {
            assert.equal(value, navigationContext);
            return navigation;
          },
          useMemo: (factory) => factory(),
          useState: (initial) => [typeof initial === "function" ? initial() : initial, () => {}],
          useEffect: () => {},
          useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot) {
            store = { subscribe, getSnapshot, getServerSnapshot };
            return getSnapshot();
          },
        };
      throw new Error("Unexpected dependency: " + name);
    },
  };
  runInNewContext(compiled, context);
  context.exports.useMotionAllowed();
  return store;
}

test("focus reads happen in subscription; focus and blur update snapshots and clean up", () => {
  let focused = false;
  let reads = 0;
  let changes = 0;
  let removed = 0;
  const listeners = new Map();
  const store = renderHook({
    isFocused() {
      reads++;
      return focused;
    },
    addListener(event, listener) {
      listeners.set(event, listener);
      return () => { listeners.delete(event); removed++; };
    },
  });
  assert.equal(reads, 0, "SDK 58 navigation must not be read during render");
  const unsubscribe = store.subscribe(() => changes++);
  assert.equal(store.getSnapshot(), false);
  assert.equal(changes, 1);
  focused = true;
  listeners.get("focus")();
  assert.equal(store.getSnapshot(), true);
  assert.equal(changes, 2);
  listeners.get("focus")();
  assert.equal(changes, 2, "unchanged focus does not cause another update");
  focused = false;
  listeners.get("blur")();
  assert.equal(store.getSnapshot(), false);
  unsubscribe();
  assert.equal(removed, 2);
  assert.equal(listeners.size, 0);
});

test("companions outside a screen navigator keep the ambient focus fallback", () => {
  const store = renderHook(undefined);
  assert.equal(store.getSnapshot(), true);
  assert.equal(store.getServerSnapshot(), true);
  const unsubscribe = store.subscribe(() => assert.fail("no navigator to observe"));
  unsubscribe();
});
