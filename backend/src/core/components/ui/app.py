import gradio as gr
from src.components.ui.ask_runner import ask
from src.components.ui.history_helpers import load_run, history_choices, history_update
from src.components.ui.index_controls import index_status_md, ingest_build
from src.components.ui.upload_controls import save_uploads

def build_demo(cfg, api, store, get_retriever, refresh_retriever):
    with gr.Blocks(title="AnswerBoard (Layer 4)") as demo:
        gr.Markdown("## AnswerBoard — Layer 4 (Uploads + RAG + citations)\n")

        index_banner = gr.Markdown(index_status_md(cfg))

        with gr.Row():
            uploads = gr.Files(label="Upload docs (.pdf/.txt/.docx)", file_count="multiple")
        with gr.Row():
            save_btn = gr.Button("Save uploads to docs folder", variant="secondary")
            save_msg = gr.Markdown()

        with gr.Row():
            force_rebuild = gr.Checkbox(label="Force rebuild index", value=False)
            ingest_btn = gr.Button("Ingest docs → build index", variant="secondary")

        q = gr.Textbox(label="Question", lines=2, placeholder="Ask anything...")
        with gr.Row():
            rag_enabled = gr.Checkbox(label="Enable RAG", value=cfg.rag.enabled)
            top_k = gr.Slider(1, 12, value=cfg.rag.top_k, step=1, label="Top-K")
        with gr.Row():
            temp = gr.Slider(0.0, 1.0, value=cfg.default_temperature, step=0.05, label="Temperature")
            max_tokens = gr.Slider(64, 2000, value=cfg.default_max_tokens, step=32, label="Max tokens")
        run_btn = gr.Button("Run Answerboard")

        with gr.Row():
            out_a = gr.Markdown(label="Answer A")
            out_b = gr.Markdown(label="Answer B")
            out_c = gr.Markdown(label="Answer C")

        verdict = gr.Markdown(label="Agent Verdict")
        citations = gr.Markdown("No citations.")
        debug = gr.Markdown("Retrieved chunks debug will appear here.")

        gr.Markdown("### Run History")
        history = gr.Dropdown(choices=history_choices(store, cfg.max_history), label="Last runs", interactive=True)
        loaded_q = gr.Textbox(label="Loaded question", interactive=False)
        run_id_state = gr.State(value=None)

        save_btn.click(fn=lambda fs: save_uploads(fs, cfg.rag.data_dir), inputs=[uploads], outputs=[save_msg])

        def _ingest(force):
            msg = ingest_build(cfg, api, force)
            refresh_retriever()
            return f"{index_status_md(cfg)}\n\n{msg}"

        ingest_btn.click(fn=_ingest, inputs=[force_rebuild], outputs=[index_banner])

        def _ask_wrap(question, rag_en, k, t, mt):
            r = get_retriever()
            for a, b, c, v, cm, dbg, rid in ask(cfg, api, store, r, question, rag_en, k, t, mt):
                yield a, b, c, v, cm, dbg, rid

        run_btn.click(
            fn=_ask_wrap,
            inputs=[q, rag_enabled, top_k, temp, max_tokens],
            outputs=[out_a, out_b, out_c, verdict, citations, debug, run_id_state],
        ).then(
            fn=lambda rid: history_update(store, cfg.max_history, rid),
            inputs=[run_id_state],
            outputs=[history],
        )

        history.change(
            fn=lambda rid: load_run(store, rid),
            inputs=[history],
            outputs=[out_a, out_b, out_c, verdict, loaded_q, citations],
        )
    return demo
