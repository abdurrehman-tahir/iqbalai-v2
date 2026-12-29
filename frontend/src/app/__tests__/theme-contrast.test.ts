import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

// Guards the WCAG AA floor (ARCH §12.20) for text tokens whenever the palette changes.
const css = readFileSync(join(process.cwd(), "src/app/globals.css"), "utf8");
const [light = "", dark = ""] = css.split(".dark {");

function luminance(block: string, token: string): number {
  const match = block.match(new RegExp(`--${token}: ([\\d.]+) ([\\d.]+)% ([\\d.]+)%`));
  if (!match) throw new Error(`Missing token --${token}`);
  const h = Number(match[1]);
  const s = Number(match[2]) / 100;
  const l = Number(match[3]) / 100;
  const channel = (n: number) => {
    const k = (n + h / 30) % 12;
    const c = l - s * Math.min(l, 1 - l) * Math.max(-1, Math.min(k - 3, 9 - k, 1));
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * channel(0) + 0.7152 * channel(8) + 0.0722 * channel(4);
}

const PAIRS = [
  ["foreground", "background"],
  ["muted-foreground", "background"],
  ["muted-foreground", "muted"],
  ["muted-foreground", "card"],
  ["muted-foreground", "glow-peach"],
  ["primary-foreground", "primary"],
  ["accent-foreground", "accent"],
  ["destructive-foreground", "destructive"],
] as const;

describe.each([
  ["light", light],
  ["dark", dark],
])("%s theme contrast", (_name, block) => {
  it.each(PAIRS)("%s on %s meets AA (4.5:1)", (fg, bg) => {
    const a = luminance(block, fg);
    const b = luminance(block, bg);
    expect((Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05)).toBeGreaterThanOrEqual(4.5);
  });
});
