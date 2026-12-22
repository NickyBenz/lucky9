/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        canvas: "#0A0A0A",
        surface: "#121212",
        hover: "#1C1C1C",
        line: "rgba(255,255,255,0.09)",
        mute: "#A3A3A3",
        faint: "#737373",
        ink: "#FAFAFA",
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      boxShadow: {
        float: "0 16px 40px rgba(0,0,0,0.7)",
      },
    },
  },
  plugins: [],
};
