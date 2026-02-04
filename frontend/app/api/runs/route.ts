export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.BACKEND_URL || "http://localhost:8000";

export async function GET(req: Request) {
    const { searchParams } = new URL(req.url);
    const limit = searchParams.get("limit") || "20";

    const upstream = await fetch(`${BACKEND_URL}/runs?limit=${limit}`, {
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
