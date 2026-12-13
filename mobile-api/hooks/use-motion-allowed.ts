import { useCallback, useContext, useEffect, useState, useSyncExternalStore } from "react";
import { AccessibilityInfo, AppState } from "react-native";
import { NavigationContext } from "@react-navigation/native";

export function useMotionAllowed(active = true): boolean {
  const navigation = useContext(NavigationContext);
  const focused = useSyncExternalStore(
    useCallback((onChange: () => void) => {
      if (!navigation) return () => {};
      const focus = navigation.addListener("focus", onChange);
      const blur = navigation.addListener("blur", onChange);
      return () => {
        focus();
        blur();
      };
    }, [navigation]),
    useCallback(() => navigation?.isFocused() ?? true, [navigation]),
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
