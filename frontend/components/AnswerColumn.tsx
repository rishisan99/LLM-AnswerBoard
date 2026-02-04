type Props = {
    title: string;
    status?: string;
    latency?: number;
    content: string;
};

export default function AnswerColumn({
    title,
    status,
    latency,
    content,
}: Props) {
    return (
        <div className="flex flex-col border border-neutral-700 rounded bg-neutral-900">
            {/* Header */}
            <div className="px-3 py-2 border-b border-neutral-700 text-sm flex justify-between">
                <span className="font-semibold">{title}</span>
                <span className="text-xs text-neutral-400">
                    {status} {latency ? `| ${latency} ms` : ""}
                </span>
            </div>

            {/* Scrollable body */}
            <div className="p-3 text-sm overflow-y-auto h-[420px] whitespace-pre-wrap">
                {content || <span className="text-neutral-500">Waiting…</span>}
            </div>
        </div>
    );
}
