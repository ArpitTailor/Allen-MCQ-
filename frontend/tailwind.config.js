/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          50: "#EEF4FB",
          100: "#D7E5F6",
          200: "#B3CEEE",
          500: "#1E4B85",
          700: "#153A68",
          800: "#0F2A4A",
          900: "#0A1D33",
        },
        skyaccent: {
          50: "#F0F9FF",
          100: "#E0F2FE",
          400: "#38BDF8",
          500: "#0EA5E9",
          600: "#0284C7",
        },
      },
      boxShadow: {
        card: "0 4px 20px -2px rgba(15, 42, 74, 0.06), 0 2px 8px -2px rgba(15, 42, 74, 0.04)",
      },
    },
  },
  plugins: [],
};

