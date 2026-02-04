export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const BACKEND_URL = process.env.BACKEND_URL || "http://localhost:8000";
const BACKEND_ASK_PATH = process.env.BACKEND_ASK_PATH || "/ask/stream";

export async function POST(req: Request) {
    const body = await req.text();

    const upstream = await fetch(`${BACKEND_URL}${BACKEND_ASK_PATH}`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            Accept: "text/event-stream",
            "Cache-Control": "no-cache",
        },
        body,
        cache: "no-store",
    });

    if (!upstream.ok) {
        const txt = await upstream.text().catch(() => "");
        return new Response(`Upstream HTTP ${upstream.status}: ${txt}`, {
            status: upstream.status,
        });
    }

    if (!upstream.body) {
        return new Response("Upstream returned no body", { status: 502 });
    }

    // Pump upstream chunks -> downstream stream (prevents buffering)
    const reader = upstream.body.getReader();

    const stream = new ReadableStream<Uint8Array>({
        async start(controller) {
            try {
                while (true) {
                    const { value, done } = await reader.read();
                    if (done) break;
                    if (value) controller.enqueue(value);
                }
            } catch (e) {
                controller.error(e);
            } finally {
                controller.close();
                reader.releaseLock();
            }
        },
    });

    return new Response(stream, {
        status: 200,
        headers: {
            "Content-Type": "text/event-stream; charset=utf-8",
            "Cache-Control": "no-cache, no-transform",
            Connection: "keep-alive",
            "X-Accel-Buffering": "no",
        },
    });
}
