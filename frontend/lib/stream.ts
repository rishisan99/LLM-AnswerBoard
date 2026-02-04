export async function postSSE(
    url: string,
    body: any,
    onEvent: (ev: any) => void
) {
    const res = await fetch(url, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            Accept: "text/event-stream",
        },
        body: JSON.stringify(body),
        cache: "no-store",
    });

    if (!res.ok) {
        const txt = await res.text().catch(() => "");
        throw new Error(`HTTP ${res.status}: ${txt}`);
    }

    const reader = res.body?.getReader();
    if (!reader) throw new Error("No response body (stream unavailable)");

    const dec = new TextDecoder();
    let buf = "";

    while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        const parts = buf.split("\n\n");
        buf = parts.pop() || "";
        for (const p of parts) {
            const line = p.split("\n").find((x) => x.startsWith("data: "));
            if (!line) continue;
            onEvent(JSON.parse(line.slice(6)));
        }
    }
}
