import { nextui } from "@nextui-org/react";

/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
    "./node_modules/@nextui-org/theme/dist/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        'tet-primary': '#007bff',
        'tet-success': '#38a169',
        'tet-danger': '#e53e3e',
        'tet-warning': '#ed8936',
        'tet-info': '#4299e1',
      },
      fontFamily: {
        'inter': ['Inter', 'system-ui', 'sans-serif'],
        'mono': ['JetBrains Mono', 'Fira Code', 'Monaco', 'monospace'],
      },
    },
  },
  darkMode: "class",
  plugins: [nextui()],
};
