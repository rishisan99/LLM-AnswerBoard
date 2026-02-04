import { RunSummary } from "../lib/types";

export default function History({
    runs,
    onPick,
    selected,
}: {
    runs: RunSummary[];
    onPick: (id: string) => void;
    selected?: string | null;
}) {
    return (
        <div className="space-y-2 max-h-[540px] overflow-auto pr-1">
            {runs.length === 0 ? (
                <div className="text-sm text-neutral-400">No runs yet.</div>
            ) : (
                runs.map((r) => (
                    <button
                        key={r.run_id}
                        onClick={() => onPick(r.run_id)}
                        className={[
                            "w-full text-left rounded-xl border px-3 py-2",
                            selected === r.run_id
                                ? "border-neutral-600 bg-neutral-900"
                                : "border-neutral-800 bg-neutral-950 hover:bg-neutral-900/60",
                        ].join(" ")}
                    >
                        <div className="text-xs text-neutral-400">
                            {r.created_at}
                        </div>
                        <div className="text-sm text-neutral-100 line-clamp-2">
                            {r.question}
                        </div>
                    </button>
                ))
            )}
        </div>
    );
}
