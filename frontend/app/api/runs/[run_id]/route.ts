export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.BACKEND_URL || "http://localhost:8000";
const BASE = process.env.BACKEND_RUNS_ITEM_BASE || "/runs";

export async function GET(
    _req: Request,
    { params }: { params: { run_id: string } }
) {
    const upstream = await fetch(`${BACKEND_URL}${BASE}/${params.run_id}`, {
        cache: "no-store",
    });
    const txt = await upstream.text();
    return new Response(txt, {
        status: upstream.status,
        headers: {
            "Content-Type":
                upstream.headers.get("content-type") || "application/json",
        },
    });
}
