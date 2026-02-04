"use client";

import * as React from "react";
import { ThemeProvider, createTheme, CssBaseline } from "@mui/material";

const theme = createTheme({
    palette: {
        mode: "dark",
        background: { default: "#0b0f14", paper: "#11161d" },
        primary: { main: "#4da3ff" },
        secondary: { main: "#ff8a1f" },
        text: { primary: "#e6edf3", secondary: "#9aa4b2" },
        divider: "rgba(255,255,255,0.08)",
    },
    shape: { borderRadius: 10 },
    typography: {
        fontFamily:
            'ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial, "Apple Color Emoji","Segoe UI Emoji"',
        fontSize: 13,
    },
    components: {
        MuiPaper: {
            styleOverrides: {
                root: {
                    border: "1px solid rgba(255,255,255,0.08)",
                    backgroundImage: "none",
                },
            },
        },
        MuiSlider: {
            styleOverrides: {
                root: { paddingTop: 14, paddingBottom: 14 },
                rail: { opacity: 0.25 },
            },
        },
        MuiButton: {
            styleOverrides: {
                root: { textTransform: "none", fontWeight: 600 },
            },
        },
    },
});

export default function Providers({ children }: { children: React.ReactNode }) {
    return (
        <ThemeProvider theme={theme}>
            <CssBaseline />
            {children}
        </ThemeProvider>
    );
}
