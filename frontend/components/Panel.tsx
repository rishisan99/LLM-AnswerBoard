type Props = {
    title: string;
    right?: React.ReactNode;
    children: React.ReactNode;
    className?: string;
};

export default function Panel({ title, right, children, className }: Props) {
    return (
        <div
            className={
                "rounded-2xl border border-neutral-800 bg-neutral-950/60 shadow-sm " +
                (className || "")
            }
        >
            <div className="flex items-center justify-between px-4 py-3 border-b border-neutral-800">
                <div className="text-sm font-semibold text-neutral-100">
                    {title}
                </div>
                <div>{right}</div>
            </div>
            <div className="p-4">{children}</div>
        </div>
    );
}
