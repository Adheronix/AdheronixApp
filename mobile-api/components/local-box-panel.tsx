import { useCallback, useEffect, useRef, useState } from "react";
import { AppState, Modal, Platform, Pressable, ScrollView, useWindowDimensions, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useFocusEffect, useIsFocused } from "expo-router";
import { Ionicons } from "@expo/vector-icons";
import { Button, Card, Chip, Field, Notice, Row, T, C } from "./ui";
import { localBoxService, BoxBinding, LocalBoxState, NearbyBox } from "../services/local-box.service";

type Direction = "forward" | "backward" | "left" | "right";
const icons = { forward: "arrow-up", backward: "arrow-down", left: "arrow-back", right: "arrow-forward" } as const;
const message = (error: unknown) => error instanceof Error && error.name !== "AbortError" ? error.message : "We couldn’t reach your box. Keep it on the same Wi-Fi as your phone.";

function NativeBoxPanel({ owner }: { owner: string }) {
  const { width } = useWindowDimensions();
  const targetCell = Math.floor(Math.min(48, (width - 96) / 6));
  const focused = useIsFocused();
  const [boxes, setBoxes] = useState<NearbyBox[]>([]);
  const [scanning, setScanning] = useState(false);
  const [selected, setSelected] = useState<NearbyBox | null>(null);
  const [code, setCode] = useState("");
  const [address, setAddress] = useState("");
  const [error, setError] = useState("");
  const [pairing, setPairing] = useState(false);
  const [binding, setBinding] = useState<BoxBinding | null>(null);
  const [state, setState] = useState<LocalBoxState | null>(null);
  const [enabled, setEnabled] = useState(false);
  const [held, setHeld] = useState<Direction | null>(null);
  const [target, setTarget] = useState<number[][] | null>(null);
  const [following, setFollowing] = useState(false);
  const scan = useRef<AbortController | null>(null);
  const interval = useRef<ReturnType<typeof setInterval> | null>(null);
  const generation = useRef(0);
  const busy = useRef(false);

  const stop = useCallback((disable = true, send = true) => {
    generation.current++;
    if (interval.current) clearInterval(interval.current);
    interval.current = null;
    setHeld(null);
    setFollowing(false);
    if (disable) setEnabled(false);
    if (binding && send) void localBoxService.action(binding, "stop").catch(() => {});
  }, [binding]);
  useFocusEffect(useCallback(() => () => { stop(); scan.current?.abort(); }, [stop]));
  useEffect(() => {
    let active = true;
    void localBoxService.restore(owner).then((saved) => {
      if (active && saved) { setBinding(saved); setBoxes([saved]); }
    }).catch(() => {});
    return () => { active = false; };
  }, [owner]);
  useEffect(() => {
    if (!binding || !focused) return;
    let active = true;
    let polling = false;
    const poll = async () => {
      if (polling || AppState.currentState !== "active") return;
      polling = true;
      try {
        const next = await localBoxService.state(binding);
        if (active) { setState(next); if (!next.follow?.active) setFollowing(false); }
      } catch {
        if (active) { setState(null); stop(); }
      } finally { polling = false; }
    };
    void poll();
    const timer = setInterval(() => void poll(), 1000);
    const app = AppState.addEventListener("change", (next) => { if (next !== "active") stop(); });
    return () => { active = false; clearInterval(timer); app.remove(); stop(); };
  }, [binding, focused, stop]);

  async function find() {
    scan.current?.abort();
    const controller = new AbortController();
    scan.current = controller;
    setScanning(true); setError(""); setBoxes(binding ? [binding] : []);
    try {
      await localBoxService.discover((box) => setBoxes((current) =>
        [...current.filter((item) => item.deviceId !== box.deviceId), box]), controller.signal, binding ? [binding.endpoint] : []);
    } catch (e) { if (!controller.signal.aborted) setError(message(e)); }
    finally { if (scan.current === controller) setScanning(false); }
  }
  async function addAddress() {
    setError("");
    try {
      const box = await localBoxService.probe(address);
      setBoxes((current) => [...current.filter((item) => item.deviceId !== box.deviceId), box]);
      setSelected(box); setCode("");
    } catch (e) { setError(message(e)); }
  }
  async function connect() {
    if (!selected || pairing) return;
    setPairing(true); setError("");
    try {
      stop();
      const next = await localBoxService.pair(selected, code, owner);
      setBinding(next); setState(null); setSelected(null); setCode("");
    } catch (e) { setError(message(e)); }
    finally { setPairing(false); }
  }
  async function disconnect() {
    stop();
    setBinding(null); setState(null);
    await localBoxService.forget(owner);
  }
  async function begin(direction: Direction) {
    if (!binding || !enabled || !state?.motorReady || !state.wheelMapVerified || target) return;
    stop(false, false);
    const current = ++generation.current;
    setHeld(direction);
    try {
      await localBoxService.action(binding, "stop");
      if (current !== generation.current) return;
      const armed = await localBoxService.action(binding, "arm");
      if (current !== generation.current) { await localBoxService.action(binding, "stop"); return; }
      if (typeof armed.motionToken !== "string") throw new Error("Update the box controller before driving.");
      const pulse = async () => {
        if (busy.current || current !== generation.current) return;
        busy.current = true;
        try { await localBoxService.action(binding, "move", { direction, motionToken: armed.motionToken }); }
        catch (e) { if (current === generation.current) { stop(); setError(message(e)); } }
        finally { busy.current = false; }
      };
      await pulse();
      if (current === generation.current) interval.current = setInterval(() => void pulse(), 180);
    } catch (e) { if (current === generation.current) { stop(); setError(message(e)); } }
  }
  async function showTarget() {
    if (!binding) return;
    stop(); setError("");
    try { setTarget(await localBoxService.target(binding)); }
    catch (e) { setError(message(e)); }
  }
  async function follow() {
    if (!binding || !target || !state?.follow?.available) return;
    stop(true, false); setError("");
    const current = ++generation.current;
    try {
      await localBoxService.action(binding, "stop");
      if (current !== generation.current) return;
      const started = await localBoxService.action(binding, "follow-start");
      if (current !== generation.current) { await localBoxService.action(binding, "stop"); return; }
      if (typeof started.motionToken !== "string") throw new Error("Update the box before following.");
      const heartbeat = async () => {
        if (busy.current || current !== generation.current) return;
        busy.current = true;
        try { await localBoxService.action(binding, "follow-heartbeat", { motionToken: started.motionToken }); }
        catch (e) { if (current === generation.current) { stop(); setError(message(e)); } }
        finally { busy.current = false; }
      };
      await heartbeat();
      if (current === generation.current) {
        setFollowing(true);
        interval.current = setInterval(() => void heartbeat(), 180);
      }
    } catch (e) { if (current === generation.current) { stop(); setError(message(e)); } }
  }
  async function setFollowDistance() {
    if (!binding) return;
    stop(); setError("");
    try {
      await localBoxService.action(binding, "follow-reference");
      setState(await localBoxService.state(binding));
    } catch (e) { setError(message(e)); }
  }
  const direction = (value: Direction) => (
    <Pressable key={value} accessibilityRole="button" accessibilityLabel={value}
      disabled={!enabled || !state?.motorReady || !state.wheelMapVerified}
      onPressIn={() => void begin(value)} onPressOut={() => stop(false)}
      style={{ width: 64, height: 60, borderRadius: 16, alignItems: "center", justifyContent: "center",
        backgroundColor: held === value ? C.primary : C.mint, opacity: enabled && state?.motorReady ? 1 : 0.4 }}>
      <Ionicons name={icons[value]} size={27} color={held === value ? C.white : C.primary} />
    </Pressable>
  );
  return <Card>
    <Row style={{ justifyContent: "space-between", flexWrap: "wrap", gap: 10 }}>
      <T variant="h2">Connect to your box</T>
      <Button small label="Find nearby boxes" icon="search-outline" loading={scanning} onPress={() => void find()} />
    </Row>
    <T color={C.muted}>Keep your phone and MediBox on the same Wi-Fi. Allow local network access if your phone asks.</T>
    {error ? <Notice error message={error} /> : null}
    {boxes.map((box) => <Row key={box.deviceId} style={{ justifyContent: "space-between", gap: 12 }}>
      <View style={{ flex: 1, gap: 4 }}><T variant="h3">{box.name}</T><T variant="small" color={C.muted}>{box.deviceId}</T></View>
      <Button small variant="secondary" label={binding?.deviceId === box.deviceId && state ? "Reconnect" : "Connect"}
        onPress={() => { stop(); setSelected(box); setCode(""); setError(""); }} />
    </Row>)}
    {!boxes.length && !scanning ? <T variant="small" color={C.muted}>Search for your box, or enter the address shown on your Pi.</T> : null}
    <Row style={{ gap: 10, alignItems: "flex-end" }}>
      <View style={{ flex: 1 }}><Field label="Box address" value={address} onChangeText={setAddress} placeholder="192.168.0.2" autoCapitalize="none" autoCorrect={false} /></View>
      <Button small variant="secondary" label="Find" onPress={() => void addAddress()} />
    </Row>
    {binding ? <View style={{ gap: 14, paddingTop: 12, borderTopWidth: 1, borderColor: C.line }}>
      <Row style={{ justifyContent: "space-between" }}><Chip tone={state ? "green" : "neutral"} label={state ? "Connected locally" : "Box not reachable"} /><Button small variant="ghost" label="Disconnect" onPress={() => void disconnect()} /></Row>
      <T variant="small" color={C.muted}>{state?.motorError || (state?.motorReady ? "Wheel controller ready. Hold an arrow to move; release to stop." : "Connect the Arduino to the Pi and keep the box powered on.")}</T>
      <T variant="small" color={C.muted}>Front distance: {state?.distanceCm == null ? "no reading" : `${state.distanceCm} cm`}</T>
      {!state?.wheelMapVerified ? <T variant="small" color={C.muted}>Wheel positions and forward directions need to be checked before driving.</T> : null}
      <Button variant={enabled ? "secondary" : "primary"} disabled={!state?.motorReady || !state.wheelMapVerified} label={enabled ? "Driving enabled" : "Enable driving"} onPress={() => { setError(""); setEnabled(true); }} />
      <View style={{ alignItems: "center", gap: 9 }}>{direction("forward")}<Row style={{ gap: 9 }}>{direction("left")}<Button variant="danger" label="STOP" onPress={() => stop()} style={{ width: 78, height: 60 }} />{direction("right")}</Row>{direction("backward")}</View>
      <Button variant="secondary" label="Follow a tag" disabled={!state?.follow?.cameraReady} onPress={() => void showTarget()} />
      <T variant="small" color={C.muted}>{state?.follow?.reason || "The Pi camera must be ready for tag following."}</T>
    </View> : null}
    <Modal visible={!!target} animationType="slide" onRequestClose={() => { stop(); setTarget(null); }}>
      <SafeAreaView style={{ flex: 1, backgroundColor: C.white }}><ScrollView contentContainerStyle={{ flexGrow: 1, justifyContent: "center", alignItems: "center", padding: 24, gap: 16 }}>
        <T variant="h2">{following ? "Following your tag" : "Show this tag to the box"}</T>
        <View accessibilityLabel="MediBox camera tracking target" style={{ padding: 24, backgroundColor: "white" }}>
          {target?.map((row, y) => <View key={y} style={{ flexDirection: "row" }}>{row.map((cell, x) => <View key={x} style={{ width: targetCell, height: targetCell, backgroundColor: cell ? "black" : "white" }} />)}</View>)}
        </View>
        <Chip tone={state?.follow?.tagVisible ? "green" : "neutral"} label={state?.follow?.tagVisible ? "Camera sees the tag" : "Waiting for the tag"} />
        <T variant="small" color={C.muted}>Front distance: {state?.distanceCm == null ? "no reading" : `${state.distanceCm} cm`}</T>
        <T color={C.muted}>On a clear, level floor, face this screen toward the camera. {state?.follow?.referenceSet ? "Follow keeps the saved gap; use Reset stopping distance to choose a new one." : "At the distance you want to keep, tap Follow."} Walk away slowly while keeping the tag visible.</T>
        {state?.follow && !state.follow.available ? <Notice message={state.follow.reason} /> : <T variant="small" color={C.muted}>{state?.follow?.reason}</T>}
        <T variant="small" color={C.muted}>You can also print a screenshot of this tag for a wall target.</T>
        {error ? <Notice error message={error} /> : null}
        <Button label={following ? "Following" : "Follow"} disabled={following || !state?.follow?.available || !state.follow.tagVisible} onPress={() => void follow()} />
        <Button label="STOP" variant="danger" onPress={() => stop()} />
        {state?.follow?.referenceSupported ? <>
          <Button label={state.follow.referenceSet ? "Reset stopping distance" : "Set stopping distance"} variant="secondary" disabled={following || !state.follow.available || !state.follow.tagVisible} onPress={() => void setFollowDistance()} />
          <T variant="small" color={C.muted}>For a printed wall code, set the stopping distance first, then move the box farther back before tapping Follow. Reset this distance if the code’s display or print size changes.</T>
        </> : null}
        <Button label="Close" variant="ghost" onPress={() => { stop(); setTarget(null); }} />
      </ScrollView></SafeAreaView>
    </Modal>
    <Modal visible={!!selected} animationType="slide" transparent onRequestClose={() => { setSelected(null); setCode(""); }}>
      <View style={{ flex: 1, backgroundColor: "#00000066", justifyContent: "center", padding: 24 }}><Card>
        <T variant="h2">Pair {selected?.name}</T>
        <T color={C.muted}>Enter the private code from your MediBox. Pairing gives this phone control of the box.</T>
        <Field label="Pairing code" value={code} onChangeText={setCode} secureTextEntry keyboardType="number-pad" maxLength={12} autoFocus />
        {error ? <Notice error message={error} /> : null}
        <Button label="Connect" loading={pairing} disabled={!code.trim()} onPress={() => void connect()} />
        <Button label="Cancel" variant="ghost" onPress={() => { setSelected(null); setCode(""); }} />
      </Card></View>
    </Modal>
  </Card>;
}
export function LocalBoxPanel({ owner }: { owner: string }) {
  if (Platform.OS === "web") return <Card><T variant="h3">Connect from your phone</T><T color={C.muted}>Open Adheronix on your iPhone to find and pair nearby boxes.</T></Card>;
  return <NativeBoxPanel key={owner} owner={owner} />;
}
