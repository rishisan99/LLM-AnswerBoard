type TabKey = "verdict" | "citations" | "debug";

export default function Tabs({
    tab,
    setTab,
}: {
    tab: TabKey;
    setTab: (t: TabKey) => void;
}) {
    const btn = (k: TabKey, label: string) => (
        <button
            onClick={() => setTab(k)}
            className={[
                "px-3 py-2 text-sm rounded-xl border",
                tab === k
                    ? "bg-neutral-900 text-neutral-100 border-neutral-700"
                    : "bg-neutral-950 text-neutral-300 border-neutral-800 hover:bg-neutral-900/60",
            ].join(" ")}
        >
            {label}
        </button>
    );

    return (
        <div className="flex gap-2">
            {btn("verdict", "Verdict")}
            {btn("citations", "Citations")}
            {btn("debug", "Debug")}
        </div>
    );
}
