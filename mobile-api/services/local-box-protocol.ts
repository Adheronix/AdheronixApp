export interface NearbyBox {
  protocol: "adheronix.medibox.local";
  version: number;
  deviceId: string;
  name: string;
  endpoint: string;
  motorReady: boolean;
  capabilities: { manual: boolean; follow: boolean };
}
export interface BoxBinding extends NearbyBox { token: string }
export interface LocalBoxState {
  deviceId: string;
  motorReady: boolean;
  motorError: string | null;
  wheelMapVerified: boolean;
  armed: boolean;
  direction: string;
  speed: number;
  maxSpeed: number;
  distanceCm: number | null;
  follow?: { available: boolean; active: boolean; cameraReady: boolean; tagVisible: boolean; reason: string; target?: string; referenceSupported?: boolean; referenceSet?: boolean };
}
export function privateIpv4(host: string): boolean {
  const parts = host.split(".");
  if (parts.length !== 4 || parts.some((p) => !/^\d{1,3}$/.test(p) || Number(p) > 255 || String(Number(p)) !== p)) return false;
  const [a, b] = parts.map(Number);
  return a === 10 || (a === 172 && b >= 16 && b <= 31) || (a === 192 && b === 168);
}
export function localEndpoint(value: string): string {
  const input = value.trim();
  const url = new URL(input.includes("://") ? input : "http://" + input);
  if (url.protocol !== "http:" || url.username || url.password || url.search || url.hash || !["", "/"].includes(url.pathname)) throw new Error("Enter the box’s local address, such as 192.168.0.2.");
  if (!privateIpv4(url.hostname) && !/^[a-z\d](?:[a-z\d-]{0,61}[a-z\d])?\.local$/i.test(url.hostname)) throw new Error("Use a private Wi-Fi address or a .local box name.");
  return "http://" + url.hostname + ":" + (url.port || "8080");
}
export function discoveryCandidates(ip: string, preferred: string[] = []): string[] {
  const candidates = [...preferred, "http://adelonix.local:8080"];
  if (privateIpv4(ip)) {
    const subnet = ip.split(".").slice(0, 3).join(".");
    for (let n = 1; n < 255; n++) if (subnet + "." + n !== ip) candidates.push("http://" + subnet + "." + n + ":8080");
  }
  return [...new Set(candidates.map((candidate) => {
    try { return localEndpoint(candidate); } catch { return ""; }
  }).filter(Boolean))];
}
export function parseNearbyBox(value: unknown, endpoint: string): NearbyBox | null {
  if (!value || typeof value !== "object") return null;
  const record = value as Record<string, unknown>;
  if (record.protocol !== "adheronix.medibox.local" || record.version !== 1 || typeof record.deviceId !== "string" || !record.deviceId || record.deviceId.length > 128) return null;
  const caps = record.capabilities as Record<string, unknown> | undefined;
  return { protocol: record.protocol, version: 1, deviceId: record.deviceId,
    name: typeof record.name === "string" ? record.name.slice(0, 80) : "Adheronix MediBox",
    endpoint: localEndpoint(endpoint), motorReady: record.motorReady === true,
    capabilities: { manual: caps?.manual === true, follow: caps?.follow === true } };
}
