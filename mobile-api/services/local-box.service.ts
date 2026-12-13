import * as Network from "expo-network";
import { getItemAsync, setItemAsync, deleteItemAsync } from "./storage";
import { BoxBinding, LocalBoxState, NearbyBox, discoveryCandidates, localEndpoint, parseNearbyBox } from "./local-box-protocol";
export type { BoxBinding, LocalBoxState, NearbyBox } from "./local-box-protocol";

async function request(endpoint: string, path: string, body?: Record<string, unknown>, token?: string, timeout = 1800) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeout);
  try {
    const response = await fetch(localEndpoint(endpoint) + path, {
      method: body ? "POST" : "GET", redirect: "error", signal: controller.signal,
      headers: { "Content-Type": "application/json", ...(token ? { Authorization: "Bearer " + token } : {}) },
      ...(body ? { body: JSON.stringify(body) } : {}),
    });
    const text = await response.text();
    if (text.length > 16384) throw new Error("Unexpected response from the box.");
    let value;
    try { value = JSON.parse(text); } catch { throw new Error("This address did not return a MediBox response."); }
    if (!response.ok) throw new Error(typeof value.error === "string" ? value.error : "The box could not complete that request.");
    return value;
  } finally { clearTimeout(timer); }
}
const key = (owner: string) => "mediboxLocal_" + owner.replace(/[^a-z\d_-]/gi, "_");
export const localBoxService = {
  async discover(onFound: (box: NearbyBox) => void, signal: AbortSignal, preferred: string[] = []) {
    const ip = await Network.getIpAddressAsync();
    const candidates = discoveryCandidates(ip, preferred);
    let next = 0;
    const worker = async () => {
      while (!signal.aborted) {
        const endpoint = candidates[next++];
        if (!endpoint) return;
        try {
          const value = await request(endpoint, "/api/discovery", undefined, undefined, 500);
          const box = parseNearbyBox(value, endpoint);
          if (box && !signal.aborted) onFound(box);
        } catch { /* Most addresses have no box. */ }
      }
    };
    await Promise.all(Array.from({ length: 10 }, worker));
  },
  async probe(address: string) {
    const endpoint = localEndpoint(address);
    const box = parseNearbyBox(await request(endpoint, "/api/discovery"), endpoint);
    if (!box) throw new Error("No compatible MediBox was found at this address.");
    return box;
  },
  async pair(box: NearbyBox, code: string, owner: string): Promise<BoxBinding> {
    const value = await request(box.endpoint, "/api/pair", { code, client: "mobile" });
    if (typeof value.token !== "string" || value.token.length < 32 || value.deviceId !== box.deviceId) throw new Error("The box did not complete pairing. Try again.");
    const binding = { ...box, token: value.token };
    await setItemAsync(key(owner), JSON.stringify(binding));
    return binding;
  },
  async restore(owner: string): Promise<BoxBinding | null> {
    const saved = await getItemAsync(key(owner));
    if (!saved) return null;
    try {
      const value = JSON.parse(saved);
      const box = parseNearbyBox(value, value.endpoint);
      if (!box || typeof value.token !== "string" || value.token.length < 32) return null;
      return { ...box, token: value.token };
    } catch { return null; }
  },
  forget(owner: string) { return deleteItemAsync(key(owner)); },
  state(binding: BoxBinding): Promise<LocalBoxState> { return request(binding.endpoint, "/api/state", undefined, binding.token); },
  async target(binding: BoxBinding): Promise<number[][]> {
    const value = await request(binding.endpoint, "/api/follow-target", undefined, binding.token);
    if (value.dictionary !== "DICT_4X4_50" || !Array.isArray(value.cells) || value.cells.length !== 6 || value.cells.some((row: unknown) => !Array.isArray(row) || row.length !== 6 || row.some((cell) => cell !== 0 && cell !== 1))) throw new Error("Update the box to display its tracking target.");
    return value.cells;
  },
  action(binding: BoxBinding, action: string, body: Record<string, unknown> = {}) {
    if (!["arm", "stop", "move", "speed", "follow-start", "follow-heartbeat", "follow-stop", "follow-reference"].includes(action)) throw new Error("Unsupported box action.");
    return request(binding.endpoint, "/api/" + action, body, binding.token, 1200);
  },
};
