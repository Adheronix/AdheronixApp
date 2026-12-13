import { useContext, useEffect, useMemo, useState, useSyncExternalStore } from "react";
import { AccessibilityInfo, AppState } from "react-native";
import { NavigationContext } from "expo-router/react-navigation";

function createFocusStore(navigation: React.ContextType<typeof NavigationContext>) {
  let focused = true;
  return {
    getSnapshot: () => focused,
    subscribe(onChange: () => void) {
      if (!navigation) return () => {};
      const update = () => {
        const next = navigation.isFocused();
        if (next !== focused) {
          focused = next;
          onChange();
        }
      };
      const focus = navigation.addListener("focus", update);
      const blur = navigation.addListener("blur", update);
      // Read the external navigator during subscription, never during render.
      update();
      return () => {
        focus();
        blur();
      };
    },
  };
}

export function useMotionAllowed(active = true): boolean {
  const navigation = useContext(NavigationContext);
  const focusStore = useMemo(() => createFocusStore(navigation), [navigation]);
  const focused = useSyncExternalStore(
    focusStore.subscribe,
    focusStore.getSnapshot,
    () => true,
  );
  const [reduced, setReduced] = useState(true);
  const [foreground, setForeground] = useState(
    AppState.currentState !== "background" &&
      AppState.currentState !== "inactive",
  );
  useEffect(() => {
    let mounted = true;
    void AccessibilityInfo.isReduceMotionEnabled()
      .then((value) => {
        if (mounted) setReduced(value);
      })
      .catch(() => undefined);
    const preference = AccessibilityInfo.addEventListener(
      "reduceMotionChanged",
      setReduced,
    );
    const app = AppState.addEventListener("change", (state) =>
      setForeground(state === "active"),
    );
    return () => {
      mounted = false;
      preference.remove();
      app.remove();
    };
  }, []);
  return active && focused && foreground && !reduced;
}
