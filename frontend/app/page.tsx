"use client";

import * as React from "react";
import {
    Box,
    Container,
    Typography,
    Paper,
    Stack,
    TextField,
    Button,
    FormControlLabel,
    Switch,
    Slider,
    Divider,
    Chip,
    Tabs,
    Tab,
    Snackbar,
    Alert,
    Accordion,
    AccordionSummary,
    AccordionDetails,
    Select,
    MenuItem,
    InputLabel,
    FormControl,
    IconButton,
} from "@mui/material";
import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import RefreshIcon from "@mui/icons-material/Refresh";
import UploadIcon from "@mui/icons-material/Upload";

import { postSSE } from "@/lib/stream";
import type { AskBody, StreamUpdate, RunSummary, RunRecord } from "@/lib/types";
import MarkdownBox from "@/components/MarkdownBox";

type ColState = {
    title: string;
    status: "idle" | "streaming" | "done" | "error";
    text: string;
    ms?: number;
};

function TabPanel({
    value,
    index,
    children,
}: {
    value: number;
    index: number;
    children: React.ReactNode;
}) {
    if (value !== index) return null;
    return <Box sx={{ pt: 1.25 }}>{children}</Box>;
}

function deriveColPatch(text: string): Partial<ColState> {
    const t = text || "";

    // Error detection
    if (t.includes("[ERROR]") || /\berror\b/i.test(t)) {
        return { status: "error" };
    }

    // Done detection: matches "✅ done | 4619 ms" (your current format)
    const m = t.match(/✅\s*done\s*\|\s*(\d+)\s*ms/i);
    if (m) {
        return { status: "done", ms: Number(m[1]) };
    }

    // Otherwise it's still streaming
    return { status: "streaming" };
}

function AnswerColumn({ col }: { col: ColState }) {
    const badge =
        col.status === "done" ? (
            <Chip
                size="small"
                color="success"
                label={col.ms ? `done | ${col.ms} ms` : "done"}
            />
        ) : col.status === "streaming" ? (
            <Chip size="small" color="warning" label="streaming…" />
        ) : col.status === "error" ? (
            <Chip size="small" color="error" label="error" />
        ) : (
            <Chip size="small" label="idle" />
        );

    return (
        <Paper sx={{ height: 560, overflow: "hidden" }}>
            <Box
                sx={{
                    position: "sticky",
                    top: 0,
                    zIndex: 2,
                    px: 1.5,
                    py: 1,
                    bgcolor: "background.paper",
                    borderBottom: "1px solid",
                    borderColor: "divider",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 1,
                }}
            >
                <Typography variant="subtitle2" sx={{ fontWeight: 800 }}>
                    {col.title}
                </Typography>
                {badge}
            </Box>

            <Box
                sx={{
                    height: "calc(560px - 46px)",
                    overflowY: "auto",
                    px: 1.5,
                    py: 1.25,
                }}
            >
                {col.text ? (
                    <MarkdownBox value={col.text} />
                ) : (
                    <Typography color="text.secondary">Waiting…</Typography>
                )}
            </Box>
        </Paper>
    );
}

const clamp = (v: number, lo: number, hi: number) =>
    Math.max(lo, Math.min(hi, v));

export default function Page() {
    const [indexStatus, setIndexStatus] =
        React.useState<string>("Checking index…");

    async function refreshIndexStatus() {
        try {
            const res = await fetch("/api/rag/status", { cache: "no-store" });
            const data = await res.json();
            setIndexStatus(String(data?.message || "Unknown index status"));
            console.log("RAG status:", data);
        } catch {
            setIndexStatus("⚠️ Unable to fetch index status");
        }
    }
    const verdictRef = React.useRef<string>("");
    const runIdRef = React.useRef<string>("");
    const finalVerdictRef = React.useRef<string>("");

    // ask controls
    const [question, setQuestion] = React.useState(
        "What are ethical concerns in AI?"
    );
    const [ragEnabled, setRagEnabled] = React.useState(false);
    const [topK, setTopK] = React.useState(5);
    const [temperature, setTemperature] = React.useState(0.2);
    const [maxTokens, setMaxTokens] = React.useState(700);

    // streaming state
    const [running, setRunning] = React.useState(false);
    const [runId, setRunId] = React.useState<string | null>(null);

    const [cols, setCols] = React.useState<{
        a: ColState;
        b: ColState;
        c: ColState;
    }>({
        a: { title: "ChatGPT", status: "idle", text: "" },
        b: { title: "Claude", status: "idle", text: "" },
        c: { title: "Gemini", status: "idle", text: "" },
    });

    const [verdict, setVerdict] = React.useState("");
    const [citations, setCitations] = React.useState("");
    const [debug, setDebug] = React.useState("");
    const [tab, setTab] = React.useState(0);

    // uploads + ingest
    const [files, setFiles] = React.useState<File[]>([]);
    const [forceRebuild, setForceRebuild] = React.useState(false);

    // run history
    const [history, setHistory] = React.useState<RunSummary[]>([]);
    const [selectedRun, setSelectedRun] = React.useState<string>("");

    // snackbar
    const [toast, setToast] = React.useState<{
        open: boolean;
        msg: string;
        sev: "success" | "info" | "warning" | "error";
    }>({
        open: false,
        msg: "",
        sev: "info",
    });
    const notify = (
        msg: string,
        sev: "success" | "info" | "warning" | "error" = "info"
    ) => setToast({ open: true, msg, sev });

    function setCol(key: "a" | "b" | "c", patch: Partial<ColState>) {
        setCols((prev) => ({ ...prev, [key]: { ...prev[key], ...patch } }));
    }

    // ---------- API helpers ----------
    async function apiJson<T>(url: string, init?: RequestInit): Promise<T> {
        const res = await fetch(url, { cache: "no-store", ...init });
        const txt = await res.text();
        if (!res.ok) throw new Error(`HTTP ${res.status}: ${txt}`);
        return txt ? (JSON.parse(txt) as T) : ({} as T);
    }
    const [manualCtx, setManualCtx] = React.useState<string>("");

    // ---------- Run ask ----------
    async function runAsk() {
        const q = question.trim();
        if (!q || running) return;

        setRunning(true);
        setRunId(null);

        setCol("a", { status: "streaming", text: "", ms: undefined });
        setCol("b", { status: "streaming", text: "", ms: undefined });
        setCol("c", { status: "streaming", text: "", ms: undefined });
        setVerdict("");
        setCitations("");
        setDebug("");

        const body: AskBody = {
            question: q,
            rag_enabled: ragEnabled,
            top_k: topK,
            temperature,
            max_tokens: maxTokens,

            // ✅ ALWAYS include if present
            manual_context: manualCtx?.trim() ? manualCtx.trim() : undefined,
        };

        const t0 = performance.now();

        verdictRef.current = "";
        runIdRef.current = "";
        finalVerdictRef.current = "";
        setVerdict("");
        setCitations("");
        setDebug("");

        try {
            const sseUrl =
                (process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000") +
                "/ask/stream";

            await postSSE(sseUrl, body, (ev: StreamUpdate) => {
                if (typeof ev.a === "string") {
                    const patch = deriveColPatch(ev.a);
                    setCol("a", { text: ev.a, ...patch });
                }
                if (typeof ev.b === "string") {
                    const patch = deriveColPatch(ev.b);
                    setCol("b", { text: ev.b, ...patch });
                }
                if (typeof ev.c === "string") {
                    const patch = deriveColPatch(ev.c);
                    setCol("c", { text: ev.c, ...patch });
                }

                // 1) Stream judge progress LIVE (changes allowed) until final verdict arrives
                if (
                    typeof ev.judge_progress === "string" &&
                    !finalVerdictRef.current
                ) {
                    const prog = ev.judge_progress;
                    if (prog !== verdictRef.current) {
                        verdictRef.current = prog;
                        setVerdict(prog);
                    }
                }

                // 2) Final verdict: lock it ONCE and keep it stable
                if (typeof ev.verdict_final === "string") {
                    const vfinal = ev.verdict_final.trim();
                    if (vfinal && vfinal !== finalVerdictRef.current) {
                        finalVerdictRef.current = vfinal;
                        verdictRef.current = vfinal;
                        setVerdict(vfinal);
                    }
                }

                // 3) Backward compatibility (if backend still sends ev.verdict)
                if (
                    typeof ev.verdict === "string" &&
                    !finalVerdictRef.current
                ) {
                    const v = ev.verdict;
                    if (v !== verdictRef.current) {
                        verdictRef.current = v;
                        setVerdict(v);
                    }
                }

                if (typeof ev.citations === "string") {
                    const c = ev.citations.trim();
                    if (c) setCitations(c);
                }

                if (typeof ev.debug === "string") {
                    const d = ev.debug.trim();
                    if (d) setDebug(d);
                }

                if (typeof ev.run_id === "string" && ev.run_id) {
                    runIdRef.current = ev.run_id;
                    setRunId(ev.run_id);
                }

                if (ev.ok === false) {
                    setCol("a", { status: "error" });
                    setCol("b", { status: "error" });
                    setCol("c", { status: "error" });
                }
            });

            const elapsed = Math.round(performance.now() - t0);
            setCol("a", { status: "done", ms: cols.a.ms ?? elapsed });
            setCol("b", { status: "done", ms: cols.b.ms ?? elapsed });
            setCol("c", { status: "done", ms: cols.c.ms ?? elapsed });
            notify("Run completed", "success");
            await refreshHistory();
        } catch (e: any) {
            const msg = e?.message ?? "Failed to run.";
            setCol("a", { status: "error", text: msg });
            setCol("b", { status: "error", text: msg });
            setCol("c", { status: "error", text: msg });
            notify(msg, "error");
        } finally {
            setRunning(false);
        }
    }

    // ---------- Uploads ----------
    function addFiles(newFiles: File[]) {
        const merged = [...files, ...newFiles];
        const uniq = Array.from(
            new Map(
                merged.map((f) => [`${f.name}-${f.size}-${f.lastModified}`, f])
            ).values()
        );
        setFiles(uniq);

        // ✅ Extract text from .txt (simple + reliable)
        newFiles.forEach(async (f) => {
            if (f.name.toLowerCase().endsWith(".txt")) {
                const txt = await f.text();
                setManualCtx((prev) => {
                    const header = `\n\n---\n[UPLOAD: ${f.name}]\n`;
                    return (prev || "") + header + txt;
                });
            }
        });
    }

    async function uploadDocs() {
        if (!files.length) return notify("Select files first.", "warning");

        const fd = new FormData();
        files.forEach((f) => fd.append("files", f)); // backend should accept `files`

        try {
            const res = await fetch("/api/rag/upload", {
                method: "POST",
                body: fd,
                cache: "no-store",
            });
            const txt = await res.text();
            if (!res.ok) throw new Error(`HTTP ${res.status}: ${txt}`);
            notify("Uploaded docs successfully.", "success");
            await refreshIndexStatus();
        } catch (e: any) {
            notify(e?.message ?? "Upload failed.", "error");
        }
    }

    async function ingestDocs() {
        try {
            await apiJson<any>("/api/rag/ingest", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ force: forceRebuild }),
            });
            notify("Ingest started / index built.", "success");
            await refreshIndexStatus();
        } catch (e: any) {
            notify(e?.message ?? "Ingest failed.", "error");
        }
    }

    // ---------- Run history ----------
    async function refreshHistory() {
        try {
            const list = await apiJson<RunSummary[]>("/api/runs");
            setHistory(list);
        } catch (e: any) {
            // don’t spam if endpoint differs; show once
            console.warn(e);
        }
    }

    async function loadRun(run_id: string) {
        try {
            const rec = await apiJson<RunRecord>(`/api/runs/${run_id}`);
            setSelectedRun(run_id);

            setQuestion(rec.question);

            // map answers -> a/b/c by order (or model names)
            const ans = rec.answers || [];
            const a = ans[0]?.answer ?? "";
            const b = ans[1]?.answer ?? "";
            const c = ans[2]?.answer ?? "";

            setCol("a", { text: a, status: "done", ms: ans[0]?.latency_ms });
            setCol("b", { text: b, status: "done", ms: ans[1]?.latency_ms });
            setCol("c", { text: c, status: "done", ms: ans[2]?.latency_ms });

            setVerdict(
                rec.verdict?.final_answer ||
                    rec.verdict?.raw_judge_output ||
                    rec.verdict?.rationale ||
                    ""
            );
            setCitations(rec.citations_md || "");
            setDebug(rec.debug_md || "");
            setRunId(rec.run_id);

            notify("Loaded run into UI.", "success");
        } catch (e: any) {
            notify(e?.message ?? "Failed to load run.", "error");
        }
    }

    React.useEffect(() => {
        refreshHistory();
        refreshIndexStatus();
    }, []);

    // ---------- UI ----------
    return (
        <Box sx={{ minHeight: "100vh", py: 4 }}>
            <Container maxWidth="lg">
                <Stack spacing={1.5}>
                    <Box>
                        <Typography variant="h6" sx={{ fontWeight: 900 }}>
                            AnswerBoard — Layer 5
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                            FastAPI backend + Next.js UI (streaming)
                        </Typography>
                    </Box>

                    <Paper
                        sx={{
                            px: 1.5,
                            py: 1,
                            display: "flex",
                            justifyContent: "space-between",
                            gap: 2,
                        }}
                    >
                        <Typography variant="body2">
                            <b>{indexStatus}</b>
                        </Typography>

                        <Chip
                            size="small"
                            label={runId ? `run_id: ${runId}` : "run_id: —"}
                            variant="outlined"
                        />
                    </Paper>

                    {/* Uploads + Ingest (Layer 4 block) */}
                    <Paper sx={{ p: 2 }}>
                        <Stack spacing={1.5}>
                            <Box
                                sx={{
                                    display: "flex",
                                    justifyContent: "space-between",
                                    gap: 2,
                                    flexWrap: "wrap",
                                }}
                            >
                                <Typography
                                    variant="subtitle2"
                                    sx={{ fontWeight: 800 }}
                                >
                                    Upload docs (.pdf/.txt/.docx)
                                </Typography>
                                <Button
                                    startIcon={<UploadIcon />}
                                    component="label"
                                    variant="outlined"
                                    size="small"
                                >
                                    Choose files
                                    <input
                                        hidden
                                        multiple
                                        type="file"
                                        accept=".pdf,.txt,.docx"
                                        onChange={(e) =>
                                            addFiles(
                                                Array.from(e.target.files || [])
                                            )
                                        }
                                    />
                                </Button>
                            </Box>

                            <Box
                                onDragOver={(e) => e.preventDefault()}
                                onDrop={(e) => {
                                    e.preventDefault();
                                    addFiles(
                                        Array.from(e.dataTransfer.files || [])
                                    );
                                }}
                                sx={{
                                    height: 170,
                                    borderRadius: 2,
                                    border: "1px dashed rgba(255,255,255,0.18)",
                                    bgcolor: "rgba(255,255,255,0.03)",
                                    display: "flex",
                                    alignItems: "center",
                                    justifyContent: "center",
                                    textAlign: "center",
                                    color: "text.secondary",
                                }}
                            >
                                <Box>
                                    <Typography sx={{ fontWeight: 700 }}>
                                        Drop files here
                                    </Typography>
                                    <Typography variant="body2">
                                        or click “Choose files”
                                    </Typography>
                                </Box>
                            </Box>

                            {files.length > 0 && (
                                <Paper variant="outlined" sx={{ p: 1.25 }}>
                                    <Typography
                                        variant="caption"
                                        color="text.secondary"
                                    >
                                        Selected:
                                    </Typography>
                                    <Box component="ul" sx={{ m: 0.5, pl: 2 }}>
                                        {files.map((f) => (
                                            <li
                                                key={`${f.name}-${f.size}-${f.lastModified}`}
                                            >
                                                <Typography variant="body2">
                                                    {f.name}{" "}
                                                    <span
                                                        style={{ opacity: 0.7 }}
                                                    >
                                                        (
                                                        {Math.round(
                                                            f.size / 1024
                                                        )}{" "}
                                                        KB)
                                                    </span>
                                                </Typography>
                                            </li>
                                        ))}
                                    </Box>
                                </Paper>
                            )}

                            <Box
                                sx={{
                                    display: "flex",
                                    gap: 1,
                                    flexWrap: "wrap",
                                }}
                            >
                                <Button variant="outlined" onClick={uploadDocs}>
                                    Save uploads to docs folder
                                </Button>

                                <Button
                                    variant="outlined"
                                    onClick={ingestDocs}
                                    sx={{ ml: "auto" }}
                                >
                                    Ingest docs → build index
                                </Button>
                            </Box>
                        </Stack>
                    </Paper>

                    {/* Ask controls */}
                    <Paper sx={{ p: 2 }}>
                        <Stack spacing={2}>
                            <Box>
                                <Typography
                                    variant="subtitle2"
                                    sx={{ mb: 0.75, fontWeight: 800 }}
                                >
                                    Question
                                </Typography>
                                <TextField
                                    value={question}
                                    onChange={(e) =>
                                        setQuestion(e.target.value)
                                    }
                                    placeholder="Ask anything…"
                                    fullWidth
                                    multiline
                                    minRows={3}
                                />
                            </Box>

                            <Divider />

                            <Box
                                sx={{
                                    display: "flex",
                                    gap: 2,
                                    flexWrap: "wrap",
                                    alignItems: "center",
                                }}
                            >
                                <FormControlLabel
                                    control={
                                        <Switch
                                            checked={ragEnabled}
                                            onChange={(e) =>
                                                setRagEnabled(e.target.checked)
                                            }
                                        />
                                    }
                                    label="Enable RAG"
                                />

                                <Box sx={{ flex: 1, minWidth: 220 }}>
                                    <Typography
                                        variant="caption"
                                        color="text.secondary"
                                    >
                                        Top-K
                                    </Typography>
                                    <Slider
                                        value={topK}
                                        onChange={(_, v) =>
                                            setTopK(v as number)
                                        }
                                        min={1}
                                        max={12}
                                        step={1}
                                        valueLabelDisplay="auto"
                                        color="secondary"
                                    />
                                </Box>

                                <Box sx={{ flex: 1, minWidth: 220 }}>
                                    <Typography
                                        variant="caption"
                                        color="text.secondary"
                                    >
                                        Temperature
                                    </Typography>
                                    <Slider
                                        value={temperature}
                                        onChange={(_, v) =>
                                            setTemperature(
                                                clamp(v as number, 0, 1)
                                            )
                                        }
                                        min={0}
                                        max={1}
                                        step={0.05}
                                        valueLabelDisplay="auto"
                                        color="secondary"
                                    />
                                </Box>

                                <Box sx={{ flex: 1, minWidth: 220 }}>
                                    <Typography
                                        variant="caption"
                                        color="text.secondary"
                                    >
                                        Max tokens
                                    </Typography>
                                    <Slider
                                        value={maxTokens}
                                        onChange={(_, v) =>
                                            setMaxTokens(
                                                clamp(v as number, 64, 2000)
                                            )
                                        }
                                        min={64}
                                        max={2000}
                                        step={32}
                                        valueLabelDisplay="auto"
                                        color="secondary"
                                    />
                                </Box>
                            </Box>

                            <Button
                                onClick={runAsk}
                                disabled={running}
                                size="large"
                                variant="outlined"
                                sx={{
                                    borderWidth: 2,
                                    py: 1.2,
                                    fontSize: 14,
                                    "&:hover": { borderWidth: 2 },
                                }}
                            >
                                {running ? "Running…" : "Run Answerboard"}
                            </Button>
                        </Stack>
                    </Paper>

                    {/* 3 model columns */}
                    <Box
                        sx={{
                            display: "grid",
                            gridTemplateColumns: {
                                xs: "1fr",
                                md: "repeat(3, 1fr)",
                            },
                            gap: 2,
                        }}
                    >
                        <AnswerColumn col={cols.a} />
                        <AnswerColumn col={cols.b} />
                        <AnswerColumn col={cols.c} />
                    </Box>

                    {/* Verdict/Citations/Debug */}
                    <Paper sx={{ p: 1.5 }}>
                        <Tabs
                            value={tab}
                            onChange={(_, v) => setTab(v)}
                            variant="scrollable"
                            scrollButtons="auto"
                        >
                            <Tab label="Verdict" />
                            <Tab label="Citations" />
                            <Tab label="Debug" />
                        </Tabs>

                        <TabPanel value={tab} index={0}>
                            {verdict ? (
                                <MarkdownBox value={verdict} />
                            ) : (
                                <Typography color="text.secondary">
                                    Waiting…
                                </Typography>
                            )}
                        </TabPanel>

                        <TabPanel value={tab} index={1}>
                            {citations ? (
                                <MarkdownBox value={citations} />
                            ) : (
                                <Typography color="text.secondary">
                                    No citations.
                                </Typography>
                            )}
                        </TabPanel>

                        <TabPanel value={tab} index={2}>
                            {debug ? (
                                <MarkdownBox value={debug} />
                            ) : (
                                <Typography color="text.secondary">
                                    No debug output.
                                </Typography>
                            )}
                        </TabPanel>
                    </Paper>

                    {/* Run History (Gradio-like block) */}
                    <Accordion defaultExpanded={false}>
                        <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                            <Typography sx={{ fontWeight: 800 }}>
                                Run History
                            </Typography>
                        </AccordionSummary>
                        <AccordionDetails>
                            <Stack spacing={1.5}>
                                <Box
                                    sx={{
                                        display: "flex",
                                        alignItems: "center",
                                        gap: 1,
                                    }}
                                >
                                    <Typography
                                        variant="body2"
                                        sx={{ fontWeight: 700 }}
                                    >
                                        Last runs
                                    </Typography>
                                    <IconButton
                                        size="small"
                                        onClick={refreshHistory}
                                        title="Refresh history"
                                    >
                                        <RefreshIcon fontSize="small" />
                                    </IconButton>
                                </Box>

                                <FormControl fullWidth size="small">
                                    <InputLabel>Pick a run</InputLabel>
                                    <Select
                                        label="Pick a run"
                                        value={selectedRun}
                                        onChange={(e) => {
                                            const id = String(e.target.value);
                                            setSelectedRun(id);
                                            if (id) loadRun(id);
                                        }}
                                    >
                                        {history.map((h) => (
                                            <MenuItem
                                                key={h.run_id}
                                                value={h.run_id}
                                            >
                                                {h.created_at} | {h.question}
                                            </MenuItem>
                                        ))}
                                    </Select>
                                </FormControl>

                                <TextField
                                    label="Loaded question"
                                    value={question}
                                    onChange={(e) =>
                                        setQuestion(e.target.value)
                                    }
                                    fullWidth
                                    size="small"
                                />
                            </Stack>
                        </AccordionDetails>
                    </Accordion>

                    <Typography
                        variant="caption"
                        color="text.secondary"
                        sx={{ textAlign: "center", pt: 1 }}
                    >
                        Built with Material UI
                    </Typography>
                </Stack>
            </Container>

            <Snackbar
                open={toast.open}
                autoHideDuration={3500}
                onClose={() => setToast((t) => ({ ...t, open: false }))}
            >
                <Alert
                    severity={toast.sev}
                    onClose={() => setToast((t) => ({ ...t, open: false }))}
                    sx={{ width: "100%" }}
                >
                    {toast.msg}
                </Alert>
            </Snackbar>
        </Box>
    );
}
