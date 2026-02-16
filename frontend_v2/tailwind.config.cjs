/** @type {import('tailwindcss').Config} */
module.exports = {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    theme: {
        extend: {
            colors: {
                primary: "#2563eb",
                secondary: "#64748b",
                success: "#22c55e",
                warning: "#eab308",
                danger: "#ef4444",
            }
        },
    },
    plugins: [],
}
