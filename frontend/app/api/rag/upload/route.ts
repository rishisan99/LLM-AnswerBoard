export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.BACKEND_URL || "http://localhost:8000";
const PATH = process.env.BACKEND_RAG_UPLOAD_PATH || "/rag/upload";

export async function POST(req: Request) {
    const form = await req.formData();

    const upstream = await fetch(`${BACKEND_URL}${PATH}`, {
        method: "POST",
        body: form,
        cache: "no-store",
    });

    const text = await upstream.text();
    return new Response(text, {
        status: upstream.status,
        headers: {
            "Content-Type":
                upstream.headers.get("content-type") || "text/plain",
        },
    });
}
