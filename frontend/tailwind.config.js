/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        forest: {
          50: '#F1F6F3',
          100: '#DCE9E1',
          200: '#B8D3C3',
          600: '#245942',
          700: '#1B4332',
          800: '#143326',
          900: '#0D2219',
        },
        terracotta: {
          50: '#FDF5EF',
          100: '#FAE6D6',
          500: '#D97736',
          600: '#C86432',
          700: '#A44D22',
        },
        sand: {
          50: '#FAF8F4',
          100: '#F2ECE1',
          200: '#E6DEC9',
          300: '#D6CCB4',
        },
        charcoal: {
          700: '#49524D',
          800: '#2D3631',
          900: '#1C2320',
        },
      },
      fontFamily: {
        display: ['"Iowan Old Style"', '"Palatino Linotype"', 'Palatino', 'Georgia', 'serif'],
        sans: ['"Segoe UI"', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'sans-serif'],
        mono: ['ui-monospace', 'SFMono-Regular', 'Menlo', 'Consolas', 'monospace'],
      },
      boxShadow: {
        editorial: '0 1px 3px rgba(28, 35, 32, 0.06), 0 8px 24px rgba(28, 35, 32, 0.04)',
      },
    },
  },
  plugins: [],
};
