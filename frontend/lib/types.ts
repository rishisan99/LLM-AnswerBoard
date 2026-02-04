export type AskBody = {
    question: string;
    rag_enabled: boolean;
    top_k: number;
    temperature: number;
    max_tokens: number;
    manual_context?: string;
};

export type StreamUpdate = {
    a?: string;
    b?: string;
    c?: string;

    // backward compatible
    verdict?: string;

    // new judge streaming
    judge_progress?: string;
    verdict_final?: string;

    citations?: string;
    debug?: string;
    run_id?: string | null;
    manual_context?: string;
    ok?: boolean;
};

export type RunSummary = {
    run_id: string;
    created_at: string;
    question: string;
};

export type RunRecord = {
    run_id: string;
    created_at: string;
    question: string;
    answers: Array<{
        model: string;
        model_id: string;
        provider: string;
        answer: string;
        latency_ms: number;
    }>;
    verdict?: {
        chosen_model?: string;
        rationale?: string;
        final_answer?: string;
        raw_judge_output?: string;
    };
    citations_md?: string;
    debug_md?: string;
};
