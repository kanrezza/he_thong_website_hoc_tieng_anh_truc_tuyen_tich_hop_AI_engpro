// Cấu hình Tailwind dùng chung, gộp từ các đoạn tailwind.config lặp trong từng trang HTML cũ.
// Build: uv run python tools/build_css.py
module.exports = {
  content: {
    relative: true,
    files: ['../app/templates/**/*.html', '../app/static/js/**/*.js', '../../js/*.js'],
  },
  theme: {
    extend: {
      colors: {
        primary: '#002045', 'primary-container': '#1a365d', 'on-primary': '#ffffff',
        secondary: '#0061a5', 'secondary-container': '#66affe', 'on-secondary': '#ffffff',
        accent: '#e07b28', 'on-accent': '#ffffff',
        surface: '#f7fafc', 'surface-low': '#f1f4f6', 'surface-container': '#ebeef0', 'surface-high': '#e5e9eb',
        'on-surface': '#181c1e', 'on-surface-variant': '#43474e',
        outline: '#74777f', 'outline-variant': '#c4c6cf',
        error: '#ba1a1a',
      },
      fontFamily: { sans: ['Inter', 'sans-serif'] },
      // Trang chủ bo góc to hơn các trang khác: đổi bằng biến CSS ngay trong trang (templates/pages/home.html)
      borderRadius: {
        DEFAULT: 'var(--radius, 0.25rem)',
        lg: 'var(--radius-lg, 0.5rem)',
        xl: 'var(--radius-xl, 0.75rem)',
      },
      maxWidth: { container: '1280px' },
    },
  },
  plugins: [require('@tailwindcss/forms')],
};
