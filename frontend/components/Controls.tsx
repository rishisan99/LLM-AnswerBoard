import Panel from "./Panel";

export function Toggle({
    label,
    checked,
    onChange,
}: {
    label: string;
    checked: boolean;
    onChange: (v: boolean) => void;
}) {
    return (
        <label className="flex items-center gap-2 text-sm text-neutral-200 select-none">
            <input
                type="checkbox"
                checked={checked}
                onChange={(e) => onChange(e.target.checked)}
                className="accent-orange-400"
            />
            {label}
        </label>
    );
}

export function NumBox({
    label,
    value,
    onChange,
    min,
    max,
    step,
    width = "w-20",
}: {
    label: string;
    value: number;
    onChange: (v: number) => void;
    min?: number;
    max?: number;
    step?: number;
    width?: string;
}) {
    return (
        <label className="text-sm text-neutral-200 flex items-center gap-2">
            <span className="min-w-[88px]">{label}</span>
            <input
                className={`${width} rounded-lg border border-neutral-800 bg-neutral-950 px-2 py-1 text-sm`}
                type="number"
                value={value}
                min={min}
                max={max}
                step={step}
                onChange={(e) => onChange(Number(e.target.value))}
            />
        </label>
    );
}

export function Slider({
    label,
    value,
    onChange,
    min,
    max,
    step,
    rightLabel,
}: {
    label: string;
    value: number;
    onChange: (v: number) => void;
    min: number;
    max: number;
    step: number;
    rightLabel?: string;
}) {
    return (
        <div className="space-y-1 w-full">
            <div className="flex items-center justify-between text-sm text-neutral-200">
                <div className="font-medium">{label}</div>
                <div className="text-neutral-300">{rightLabel ?? value}</div>
            </div>
            <input
                type="range"
                className="w-full accent-orange-400"
                min={min}
                max={max}
                step={step}
                value={value}
                onChange={(e) => onChange(Number(e.target.value))}
            />
            <div className="flex justify-between text-xs text-neutral-500">
                <span>{min}</span>
                <span>{max}</span>
            </div>
        </div>
    );
}

export function UploadPlaceholder() {
    return (
        <Panel title="Upload docs (.pdf/.txt/.docx)">
            <div className="rounded-2xl border border-dashed border-neutral-700 bg-neutral-950/70 p-10 text-center">
                <div className="text-neutral-300">Drop files here</div>
                <div className="text-neutral-500 text-sm mt-1">
                    or click to upload (we’ll wire this next)
                </div>
                <div className="mt-4 inline-block rounded-xl border border-neutral-700 bg-neutral-900 px-3 py-2 text-xs text-neutral-300">
                    Upload UI placeholder
                </div>
            </div>
        </Panel>
    );
}
