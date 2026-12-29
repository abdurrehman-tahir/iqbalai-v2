import type { Config } from "tailwindcss";

/*
 * T-226 design-token contract. The semantic color tokens below map to the HSL
 * CSS variables defined in `src/app/globals.css` (themeable, dark-mode aware).
 * Components MUST consume these semantic names (bg-card, text-muted-foreground,
 * border-border …) rather than raw hex or palette literals. The legacy `brand`
 * scale is retained for components not yet migrated; new code uses `primary`.
 *
 * Spacing + typography use Tailwind's built-in scales (the canonical scale) —
 * see the token reference under .claude/skills/frontend-master/references/.
 */
const config: Config = {
  darkMode: ["class"],
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // Semantic tokens → globals.css CSS variables
        border: "hsl(var(--border))",
        input: "hsl(var(--input))",
        ring: "hsl(var(--ring))",
        background: "hsl(var(--background))",
        foreground: "hsl(var(--foreground))",
        primary: {
          DEFAULT: "hsl(var(--primary))",
          foreground: "hsl(var(--primary-foreground))",
        },
        secondary: {
          DEFAULT: "hsl(var(--secondary))",
          foreground: "hsl(var(--secondary-foreground))",
        },
        muted: {
          DEFAULT: "hsl(var(--muted))",
          foreground: "hsl(var(--muted-foreground))",
        },
        accent: {
          DEFAULT: "hsl(var(--accent))",
          foreground: "hsl(var(--accent-foreground))",
        },
        destructive: {
          DEFAULT: "hsl(var(--destructive))",
          foreground: "hsl(var(--destructive-foreground))",
        },
        popover: {
          DEFAULT: "hsl(var(--popover))",
          foreground: "hsl(var(--popover-foreground))",
        },
        card: {
          DEFAULT: "hsl(var(--card))",
          foreground: "hsl(var(--card-foreground))",
        },
        // Legacy brand scale — retained until components migrate to `primary`.
        // 50-500 are the peach accent (tints, highlights); 600-900 are ink (actions, text).
        brand: {
          50: "#fbf0e8",
          100: "#f8e5d8",
          200: "#f0d3c1",
          300: "#e8b99d",
          400: "#de9a76",
          500: "#b8653f",
          600: "#1d2126",
          700: "#2c3138",
          800: "#24282e",
          900: "#14171a",
        },
        // Neutral ramp tuned to the warm-grey canvas. Overrides Tailwind's
        // blue-tinted default so not-yet-migrated `gray-*` usages match.
        gray: {
          50: "#f7f7f6",
          100: "#efefee",
          200: "#e1e0de",
          300: "#cfcdca",
          400: "#96969a",
          500: "#626368",
          600: "#515257",
          700: "#3d3f44",
          800: "#2a2d32",
          900: "#1b1e22",
          950: "#111316",
        },
      },
      backgroundImage: {
        // Page canvas: soft peach/rose glow rising from the bottom edge.
        canvas:
          "radial-gradient(70% 45% at 75% 100%, hsl(var(--glow-peach) / 0.9), transparent), radial-gradient(45% 35% at 15% 100%, hsl(var(--glow-rose) / 0.8), transparent)",
      },
      borderRadius: {
        xl: "calc(var(--radius) + 4px)",
        lg: "var(--radius)",
        md: "calc(var(--radius) - 2px)",
        sm: "calc(var(--radius) - 6px)",
      },
      fontFamily: {
        sans: ["Inter", "sans-serif"],
        urdu: ["Noto Nastaliq Urdu", "serif"],
        arabic: ["Noto Naskh Arabic", "serif"],
      },
    },
  },
  plugins: [],
};

export default config;
