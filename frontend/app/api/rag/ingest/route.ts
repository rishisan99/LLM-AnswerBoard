export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.BACKEND_URL || "http://localhost:8000";
const PATH = process.env.BACKEND_RAG_INGEST_PATH || "/rag/ingest";

export async function POST(req: Request) {
    const body = await req.text();

    const upstream = await fetch(`${BACKEND_URL}${PATH}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body,
        cache: "no-store",
    });

    const text = await upstream.text();
    return new Response(text, {
        status: upstream.status,
        headers: {
            "Content-Type":
                upstream.headers.get("content-type") || "application/json",
        },
    });
}
