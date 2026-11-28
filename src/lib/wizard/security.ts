import { createHash, randomBytes, scryptSync, timingSafeEqual } from "node:crypto";

export function senhaForte(s: string) {
  return s.length >= 12 && s.length <= 128 && /[A-Z]/.test(s) && /[a-z]/.test(s) && /\d/.test(s);
}
export function hashSenha(s: string) {
  const salt = randomBytes(16).toString("hex");
  const hash = scryptSync(s, salt, 64).toString("hex");
  return `scrypt$${salt}$${hash}`;
}
export function conferirSenha(s: string, stored: string) {
  const [algorithm, salt, hash] = stored.split("$");
  if (algorithm !== "scrypt" || !/^[0-9a-f]{32}$/.test(salt || "") || !/^[0-9a-f]{128}$/.test(hash || "")) return false;
  const candidate = scryptSync(s, salt, 64);
  return timingSafeEqual(candidate, Buffer.from(hash, "hex"));
}
export function token() { return randomBytes(32).toString("hex"); }
export function sha256(s: string) { return createHash("sha256").update(s).digest("hex"); }
export function isAdmin(req: Request) {
  const expected = process.env.STR_ADMIN_API_TOKEN;
  const raw = req.headers.get("authorization") || "";
  if (!expected || expected.length < 43 || !raw.startsWith("Bearer ")) return false;
  return timingSafeEqual(Buffer.from(sha256(expected), "hex"), Buffer.from(sha256(raw.slice(7)), "hex"));
}
export function jsonError(status: number, mensagem: string) {
  return Response.json({ erro: mensagem }, { status, headers: { "Cache-Control": "no-store" } });
}
export async function lerJson(req: Request) {
  const len = Number(req.headers.get("content-length") || "0");
  if (len > 8192) return null;
  const body = await req.text();
  if (Buffer.byteLength(body, "utf8") > 8192) return null;
  try { const obj: unknown = JSON.parse(body); return obj && typeof obj === "object" && !Array.isArray(obj) ? obj as Record<string, unknown> : null; }
  catch { return null; }
}
export function texto(v: unknown, max: number) {
  return typeof v === "string" && v.trim().length > 0 && v.trim().length <= max ? v.trim() : null;
}
