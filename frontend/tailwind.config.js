/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        navy: '#172554',
        royal: '#4361EE',
        purple: '#845EC2',
        lavender: '#EDE9FE',
        sky: '#E0F2FE',
        mint: '#D1FAE5',
        coral: '#FF8A80',
        cream: '#FFF8ED'
      },
      fontFamily: {
        heading: ['Poppins', 'sans-serif'],
        body: ['Inter', 'sans-serif'],
        tamil: ['"Noto Sans Tamil"', 'sans-serif']
      }
    }
  },
  plugins: []
}
