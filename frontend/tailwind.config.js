/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          DEFAULT: '#0F1F4B',
          50: '#EEF2FF',
          100: '#E0E7FF',
          700: '#1B316E',
          800: '#14265A',
          900: '#0F1F4B',
          950: '#0A1432',
        },
        brand: {
          DEFAULT: '#4F46E5',
          hover: '#4338CA',
          light: '#EEF2FF',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
      boxShadow: {
        card: '0 1px 3px rgba(15, 31, 75, 0.06), 0 6px 18px rgba(15, 31, 75, 0.04)',
        soft: '0 4px 20px rgba(15, 31, 75, 0.08)',
      },
    },
  },
  plugins: [],
};
