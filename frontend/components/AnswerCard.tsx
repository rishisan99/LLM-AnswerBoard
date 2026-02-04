import Panel from "./Panel";

function parseHeader(raw: string) {
    const firstLine = (raw || "").split("\n")[0] || "";
    const parts = firstLine.split("|").map((s) => s.trim());
    const model = parts[0] || "";
    const status = parts[1] || "";
    const latency = parts[2] || "";
    const body = (raw || "").split("\n").slice(2).join("\n").trim();
    return { model, status, latency, body };
}

function statusTone(s: string) {
    if (s.includes("✅") || s.toLowerCase().includes("done"))
        return "bg-emerald-400";
    if (s.includes("🟡") || s.toLowerCase().includes("partial"))
        return "bg-amber-400";
    if (s.includes("🔴") || s.toLowerCase().includes("failed"))
        return "bg-rose-400";
    return "bg-orange-400";
}

export default function AnswerCard({
    value,
    highlight,
}: {
    value: string;
    highlight?: boolean;
}) {
    const { model, status, latency, body } = parseHeader(value);
    const bar = statusTone(status || "");

    return (
        <div className={highlight ? "ring-2 ring-orange-400 rounded-2xl" : ""}>
            <Panel
                title=""
                className="h-[520px]"
                right={
                    <div className="flex items-center gap-2 text-xs text-neutral-200">
                        <span className="px-2 py-1 rounded-full border border-neutral-700 bg-neutral-900">
                            {model || "—"}
                        </span>
                        <span className="px-2 py-1 rounded-full border border-neutral-700 bg-neutral-900">
                            {(status || "streaming").replace("✅", "done")}
                        </span>
                        <span className="px-2 py-1 rounded-full border border-neutral-700 bg-neutral-900">
                            {latency || "…"}
                        </span>
                    </div>
                }
            >
                {/* top progress line like Gradio */}
                <div className="h-[3px] w-full rounded-full bg-neutral-800 overflow-hidden mb-3">
                    <div className={`h-full ${bar} w-full`} />
                </div>

                <div className="h-[440px] overflow-auto rounded-xl border border-neutral-800 bg-neutral-950 p-3">
                    <pre className="whitespace-pre-wrap text-sm leading-6 text-neutral-100">
                        {body || value || ""}
                    </pre>
                </div>
            </Panel>
        </div>
    );
}
