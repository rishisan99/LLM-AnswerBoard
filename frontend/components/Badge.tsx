type Props = { text: string; tone?: "good" | "warn" | "bad" | "info" };

const tones: Record<string, string> = {
    good: "bg-emerald-500/10 text-emerald-200 border-emerald-500/30",
    warn: "bg-amber-500/10 text-amber-200 border-amber-500/30",
    bad: "bg-rose-500/10 text-rose-200 border-rose-500/30",
    info: "bg-sky-500/10 text-sky-200 border-sky-500/30",
};

export default function Badge({ text, tone = "info" }: Props) {
    return (
        <span
            className={`text-xs px-2 py-1 rounded-full border ${tones[tone]}`}
        >
            {text}
        </span>
    );
}
