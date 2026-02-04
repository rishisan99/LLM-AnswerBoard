import { NextResponse } from "next/server";

export async function GET() {
    const base =
        process.env.BACKEND_URL ||
        process.env.NEXT_PUBLIC_API_BASE ||
        "http://localhost:8000";
    const url = `${base}/rag/status`;

    const res = await fetch(url, { cache: "no-store" });
    const txt = await res.text();

    return new NextResponse(txt, {
        status: res.status,
        headers: { "Content-Type": "application/json" },
    });
}
