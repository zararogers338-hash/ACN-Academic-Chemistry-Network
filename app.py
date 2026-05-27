"""
ACN v7.1 - Gradio Interface
v7.1: Viewer fix + ARE + ACL + APL + 100% i18n
"""

def _patch_gradio_runtime():
    try:
        import gradio_client.utils as gu
        _orig_get_type = getattr(gu, 'get_type', None)
        _orig_inner = getattr(gu, '_json_schema_to_python_type', None)
        if not _orig_get_type or not _orig_inner: return
        if getattr(_orig_get_type, '_acn_patched', False): return
        def safe_get_type(schema):
            if not isinstance(schema, dict): return "Any"
            return _orig_get_type(schema)
        safe_get_type._acn_patched = True
        def safe_inner(schema, defs=None):
            if not isinstance(schema, dict): return "Any"
            if "additionalProperties" in schema and isinstance(schema["additionalProperties"], bool):
                schema = dict(schema)
                if schema["additionalProperties"]: schema["additionalProperties"] = {"type": "object"}
                else: del schema["additionalProperties"]
            return _orig_inner(schema, defs)
        gu.get_type = safe_get_type
        gu._json_schema_to_python_type = safe_inner
    except Exception: pass

_patch_gradio_runtime()

import gradio as gr
from app_core import ACNApplication
from i18n import t, set_lang, get_lang
import socket


def find_free_port(start_port=7860, max_tries=100):
    for port in range(start_port, start_port + max_tries):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('', port)); return port
        except OSError: continue
    raise RuntimeError(f"No free port in {start_port}-{start_port+max_tries}")


def create_interface():
    app = ACNApplication()

    css = """
        .gradio-container { max-width: 1600px; margin: auto; }
    .ai-btn { background: linear-gradient(135deg, #667eea, #764ba2) !important; color: white !important; border: none !important; }
    .ai-output, .ai-output * {
        color: #1e1e1e !important; background-color: #f5f5f5 !important;
        border-left: 4px solid #888888 !important; padding: 14px 18px !important;
        margin: 10px 0 !important; border-radius: 8px !important;
        font-size: 15px !important; line-height: 1.8 !important;
        font-family: system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
    }
    .ai-output strong, .ai-output b { color: #000000 !important; font-weight: 600 !important; }
    .ai-output em, .ai-output i { color: #333333 !important; }
    .ai-output code { color: #d32f2f !important; background: #e8e8e8 !important; padding: 2px 8px !important; border-radius: 4px !important; font-size: 14px !important; }
    .ai-output a { color: #1976d2 !important; text-decoration: underline !important; }
    .ai-output h1,.ai-output h2,.ai-output h3,.ai-output h4,.ai-output h5,.ai-output h6 { color: #000000 !important; margin-top: 1.2em !important; margin-bottom: 0.6em !important; }
    @media (prefers-color-scheme: dark) {
        .ai-output, .ai-output * { color: #e0e0e0 !important; background-color: #2b2b2b !important; border-left: 4px solid #666666 !important; }
        .ai-output strong, .ai-output b { color: #ffffff !important; }
        .ai-output code { color: #ff8a80 !important; background: #424242 !important; }
        .ai-output a { color: #42a5f5 !important; }
        .ai-output h1,.ai-output h2,.ai-output h3,.ai-output h4,.ai-output h5,.ai-output h6 { color: #ffffff !important; }
    }
    .dark .ai-output, .dark .ai-output * { color: #e0e0e0 !important; background-color: #2b2b2b !important; border-left: 4px solid #666666 !important; }
    .dark .ai-output strong, .dark .ai-output b { color: #ffffff !important; }
    .dark .ai-output code { color: #ff8a80 !important; background: #424242 !important; }
    .dark .prose, .dark .prose * { color: #e0e0e0 !important; }
    .dark textarea, .dark input[type="text"] { color: #e0e0e0 !important; }
    .dark .dataframe td { color: #e0e0e0 !important; background-color: #1e1e1e !important; }
    .dark .dataframe th { color: #90caf9 !important; background-color: #263238 !important; }
    """

    with gr.Blocks(css=css, title="ACN v7.1", theme=gr.themes.Soft()) as interface:
        with gr.Row():
            gr.Markdown(t("app_title"))
            lang_btn = gr.Button(t("lang_switch"), size="sm", scale=0)
            lang_state = gr.State(value="zh")
        gr.Markdown(t("app_subtitle"))

        # === AI Settings (Ollama + APL) ===
        with gr.Row():
            with gr.Accordion(t("ai_settings"), open=False):
                with gr.Row():
                    ai_model_selector = gr.Dropdown(label=t("select_model"), choices=[], scale=2)
                    ai_refresh_btn = gr.Button(t("refresh_models"), scale=1)
                    ai_temp = gr.Slider(0.0, 1.0, 0.4, step=0.1, label=t("temperature"), scale=1)
                    ai_status_box = gr.Textbox(label=t("ai_backend"), interactive=False, scale=2)
                with gr.Accordion(t("apl_settings"), open=False):
                    with gr.Row():
                        apl_url = gr.Textbox(label=t("apl_base_url"), placeholder="https://api.openai.com/v1", scale=2)
                        apl_key = gr.Textbox(label=t("apl_api_key"), placeholder="sk-...", type="password", scale=2)
                        apl_model = gr.Textbox(label=t("apl_model"), placeholder="gpt-4o-mini", scale=1)
                    with gr.Row():
                        apl_save = gr.Button(t("apl_save_btn"), size="sm")
                        apl_status = gr.Textbox(label=t("apl_status"), interactive=False, scale=2)
                    apl_save.click(fn=app.configure_apl, inputs=[apl_url, apl_key, apl_model], outputs=[apl_status])

        def refresh_ai():
            status, models = app.get_ai_status()
            return status, gr.Dropdown(choices=models, value=models[0] if models else None)
        ai_refresh_btn.click(fn=refresh_ai, outputs=[ai_status_box, ai_model_selector])
        interface.load(fn=refresh_ai, outputs=[ai_status_box, ai_model_selector])

        # Tab 1 - Files
        with gr.Tab(t("tab_files")):
            with gr.Row():
                file_input = gr.File(label=t("upload_files"), file_count="multiple")
                parse_btn = gr.Button(t("parse_btn"), variant="primary")
            parse_status = gr.Textbox(label=t("status"))
            parsed_text = gr.Textbox(label=t("parsed_content"), lines=12)
            file_metadata = gr.Textbox(label=t("metadata"), lines=6)
            parse_btn.click(fn=app.process_files, inputs=[file_input], outputs=[parse_status, parsed_text, file_metadata])
            gr.Markdown("---")
            with gr.Row():
                file_ai_btn = gr.Button(t("ai_analyze"), elem_classes=["ai-btn"])
                file_debug_btn = gr.Button(t("ai_debug"), elem_classes=["ai-btn"])
            file_ai_output = gr.Markdown(elem_classes=["ai-output"])
            file_ai_btn.click(fn=lambda m: app.ai_for_file(m), inputs=[ai_model_selector], outputs=[file_ai_output])
            file_debug_btn.click(fn=lambda m, s: app.ai_for_error(s, "file_processing", m), inputs=[ai_model_selector, parse_status], outputs=[file_ai_output])

        # Tab 2 - Concepts
        with gr.Tab(t("tab_concepts")):
            with gr.Row():
                with gr.Column(scale=1):
                    top_n_slider = gr.Slider(10, 200, 50, step=5, label=t("extract_count"))
                    min_length_slider = gr.Slider(1, 5, 2, step=1, label=t("min_term_len"))
                    include_fg = gr.Checkbox(value=True, label=t("include_fg"))
                    extract_btn = gr.Button(t("extract_btn"), variant="primary")
                with gr.Column(scale=2):
                    extract_status = gr.Textbox(label=t("status"))
                    concept_summary = gr.Textbox(label=t("concept_stats"), lines=3)
            concept_table = gr.Dataframe(label=t("concept_list"),
                headers=[t("col_term"), t("col_score"), t("col_freq"), t("col_type"), t("col_risk"), t("col_innovation")], interactive=False)
            extract_btn.click(fn=app.extract_concepts, inputs=[parsed_text, top_n_slider, min_length_slider, include_fg],
                             outputs=[extract_status, concept_summary, concept_table])
            gr.Markdown("---")
            concept_ai_btn = gr.Button(t("ai_explain"), elem_classes=["ai-btn"])
            concept_ai_output = gr.Markdown(elem_classes=["ai-output"])
            concept_ai_btn.click(fn=lambda m: app.ai_for_concepts(m), inputs=[ai_model_selector], outputs=[concept_ai_output])

        # Tab 3 - Reactions
        with gr.Tab(t("tab_reactions")):
            gr.Markdown(t("reaction_desc"))
            with gr.Row():
                reaction_type = gr.Radio(["hydrolysis", "saponification", "cracking", "conjugation"], label=t("reaction_type"), value="hydrolysis")
                intensity_slider = gr.Slider(0.1, 1.0, 0.5, step=0.1, label=t("reaction_intensity"))
                reaction_btn = gr.Button(t("reaction_btn"), variant="primary")
            reaction_status = gr.Textbox(label=t("reaction_status"))
            reaction_details = gr.Textbox(label=t("reaction_details"), lines=4)
            reaction_table = gr.Dataframe(headers=[t("col_term"), t("col_score"), t("col_freq"), t("col_type"), t("col_risk"), t("col_innovation")], interactive=False)
            reaction_btn.click(fn=app.perform_reaction, inputs=[reaction_type, intensity_slider], outputs=[reaction_status, reaction_details, reaction_table])
            gr.Markdown("---")
            rxn_ai_btn = gr.Button(t("ai_explain"), elem_classes=["ai-btn"])
            rxn_ai_output = gr.Markdown(elem_classes=["ai-output"])
            rxn_ai_btn.click(fn=lambda m, rt, i, d: app.ai_for_reaction(rt, i, d, m), inputs=[ai_model_selector, reaction_type, intensity_slider, reaction_details], outputs=[rxn_ai_output])

        # Tab 4 - Network
        with gr.Tab(t("tab_network")):
            with gr.Row():
                with gr.Column(scale=1):
                    window_size = gr.Slider(20, 200, 50, step=10, label=t("window_size"))
                    min_weight = gr.Slider(0.1, 5.0, 1.0, step=0.1, label=t("min_weight"))
                    build_btn = gr.Button(t("build_btn"), variant="primary")
                    build_3d_btn = gr.Button(t("build_3d_btn"), variant="secondary")
                with gr.Column(scale=2):
                    build_status = gr.Textbox(label=t("build_status"))
                    network_metrics = gr.Textbox(label=t("network_metrics"), lines=8)
                    top_nodes_df = gr.Dataframe(label=t("top_nodes"), headers=["Node", "Centrality"], interactive=False)
            network_viz = gr.HTML()
            network_3d_viz = gr.HTML()
            build_btn.click(fn=lambda ws, mw: app.build_network(ws, mw), inputs=[window_size, min_weight], outputs=[build_status, network_metrics, top_nodes_df, network_viz])
            build_3d_btn.click(fn=lambda: app.create_3d_visualization(), outputs=[build_status, network_3d_viz])
            gr.Markdown("---")
            net_ai_btn = gr.Button(t("ai_analyze"), elem_classes=["ai-btn"])
            net_ai_output = gr.Markdown(elem_classes=["ai-output"])
            net_ai_btn.click(fn=lambda m: app.ai_for_network(m), inputs=[ai_model_selector], outputs=[net_ai_output])

        # Tab 5 - Quantum
        with gr.Tab(t("tab_quantum")):
            gr.Markdown(t("quantum_models_core"))
            quantum_btn = gr.Button(t("quantum_btn"), variant="primary", size="lg")
            quantum_status = gr.Textbox(label=t("quantum_status"))
            quantum_summary = gr.Markdown(elem_classes=["ai-output"])
            gr.Markdown(t("quantum_models_core"))
            model_vizs = {}
            for key in ["rutherford", "energy", "spectrum", "pes", "phase", "thermo"]:
                with gr.Accordion(t(f"acc_{key}"), open=False):
                    model_vizs[key] = gr.HTML()
                    ai_btn = gr.Button(t("ai_explain"), elem_classes=["ai-btn"], size="sm")
                    ai_out = gr.Markdown(elem_classes=["ai-output"])
                    q_map = {"rutherford": "rutherford", "energy": "spectral", "spectrum": "spectral", "pes": "potential_energy_surface", "phase": "phase_transitions", "thermo": "thermodynamics"}
                    ai_btn.click(fn=lambda m, k=q_map.get(key, key): app.ai_for_quantum_model(k, m), inputs=[ai_model_selector], outputs=[ai_out])
            gr.Markdown(t("quantum_models_ext"))
            for key in ["catalysis", "toxicity", "decay", "lifecycle", "kinetics", "shift", "defect"]:
                with gr.Accordion(t(f"acc_{key}"), open=False):
                    model_vizs[key] = gr.HTML()
                    ai_btn = gr.Button(t("ai_explain"), elem_classes=["ai-btn"], size="sm")
                    ai_out = gr.Markdown(elem_classes=["ai-output"])
                    q_map2 = {"catalysis": "catalysis", "toxicity": "toxicity", "decay": "decay", "lifecycle": "lifecycle", "kinetics": "kinetics", "shift": "spectral_shift", "defect": "defects"}
                    ai_btn.click(fn=lambda m, k=q_map2.get(key, key): app.ai_for_quantum_model(k, m), inputs=[ai_model_selector], outputs=[ai_out])
            quantum_btn.click(fn=app.run_quantum_analysis,
                outputs=[quantum_status, quantum_summary, model_vizs["rutherford"], model_vizs["energy"], model_vizs["spectrum"],
                        model_vizs["pes"], model_vizs["phase"], model_vizs["thermo"], model_vizs["catalysis"], model_vizs["toxicity"],
                        model_vizs["decay"], model_vizs["lifecycle"], model_vizs["kinetics"], model_vizs["shift"], model_vizs["defect"]])

        # Tab 6 - Path Integral
        with gr.Tab(t("tab_path")):
            with gr.Row():
                start_concept = gr.Textbox(label=t("start_concept"), placeholder="e.g. benzene")
                max_depth = gr.Slider(2, 10, 5, step=1, label=t("max_depth"))
                path_btn = gr.Button(t("path_btn"), variant="primary")
            path_status = gr.Textbox(label=t("status"))
            path_result = gr.Markdown(elem_classes=["ai-output"])
            path_btn.click(fn=app.run_path_integral, inputs=[start_concept, max_depth], outputs=[path_status, path_result])

        # Tab 7 - Counterfactual
        with gr.Tab(t("tab_counterfactual")):
            with gr.Row():
                cf_target = gr.Textbox(label=t("cf_target"))
                cf_btn = gr.Button(t("cf_btn"), variant="primary")
            cf_status = gr.Textbox(label=t("status"))
            cf_result = gr.Markdown(elem_classes=["ai-output"])
            cf_btn.click(fn=app.run_counterfactual, inputs=[cf_target], outputs=[cf_status, cf_result])

        # Tab 8 - ARE (Academic Reaction Engine) — external plugin
        with gr.Tab(t("tab_are")):
            gr.Markdown(t("are_desc"))
            with gr.Accordion(t("are_ablation_title"), open=False):
                gr.Markdown(t("are_ablation_desc"))
                with gr.Row():
                    are_abl_t = gr.Textbox(label=t("are_ablation_target"))
                    are_abl_btn = gr.Button(t("are_ablation_btn"), variant="primary")
                are_abl_s = gr.Textbox(label=t("status"))
                are_abl_r = gr.Markdown(elem_classes=["ai-output"])
                are_abl_ctx = gr.State("")
                are_abl_btn.click(fn=app.are_run_ablation, inputs=[are_abl_t], outputs=[are_abl_s, are_abl_r, are_abl_ctx])
                are_abl_ai = gr.Button(t("ai_explain"), elem_classes=["ai-btn"], size="sm")
                are_abl_ao = gr.Markdown(elem_classes=["ai-output"])
                are_abl_ai.click(fn=lambda m, c: app.are_ai(c, m), inputs=[ai_model_selector, are_abl_ctx], outputs=[are_abl_ao])

            with gr.Accordion(t("are_catalysis_title"), open=False):
                gr.Markdown(t("are_catalysis_desc"))
                with gr.Row():
                    are_cat_n = gr.Textbox(label=t("are_catalyst_name"))
                    are_cat_btn = gr.Button(t("are_catalysis_btn"), variant="primary")
                are_cat_s = gr.Textbox(label=t("status"))
                are_cat_r = gr.Markdown(elem_classes=["ai-output"])
                are_cat_ctx = gr.State("")
                are_cat_btn.click(fn=app.are_run_catalysis, inputs=[are_cat_n], outputs=[are_cat_s, are_cat_r, are_cat_ctx])
                are_cat_ai = gr.Button(t("ai_explain"), elem_classes=["ai-btn"], size="sm")
                are_cat_ao = gr.Markdown(elem_classes=["ai-output"])
                are_cat_ai.click(fn=lambda m, c: app.are_ai(c, m), inputs=[ai_model_selector, are_cat_ctx], outputs=[are_cat_ao])

            with gr.Accordion(t("are_phase_title"), open=False):
                gr.Markdown(t("are_phase_desc"))
                with gr.Row():
                    are_res = gr.Slider(0, 1, 0.5, step=0.05, label=t("are_resource"))
                    are_cit = gr.Slider(0, 1, 0.5, step=0.05, label=t("are_citation"))
                    are_div = gr.Slider(0, 1, 0.5, step=0.05, label=t("are_diversity"))
                are_ph_btn = gr.Button(t("are_phase_btn"), variant="primary")
                are_ph_s = gr.Textbox(label=t("status"))
                are_ph_r = gr.Markdown(elem_classes=["ai-output"])
                are_ph_ctx = gr.State("")
                are_ph_btn.click(fn=app.are_run_phase, inputs=[are_res, are_cit, are_div], outputs=[are_ph_s, are_ph_r, are_ph_ctx])
                are_ph_ai = gr.Button(t("ai_explain"), elem_classes=["ai-btn"], size="sm")
                are_ph_ao = gr.Markdown(elem_classes=["ai-output"])
                are_ph_ai.click(fn=lambda m, c: app.are_ai(c, m), inputs=[ai_model_selector, are_ph_ctx], outputs=[are_ph_ao])

            with gr.Accordion(t("are_toxicity_title"), open=False):
                gr.Markdown(t("are_toxicity_desc"))
                with gr.Row():
                    are_steps = gr.Slider(5, 50, 20, step=5, label=t("are_timesteps"))
                    are_tox_btn = gr.Button(t("are_toxicity_btn"), variant="primary")
                are_tox_s = gr.Textbox(label=t("status"))
                are_tox_r = gr.Markdown(elem_classes=["ai-output"])
                are_tox_ctx = gr.State("")
                are_tox_btn.click(fn=app.are_run_toxicity, inputs=[are_steps], outputs=[are_tox_s, are_tox_r, are_tox_ctx])
                are_tox_ai = gr.Button(t("ai_explain"), elem_classes=["ai-btn"], size="sm")
                are_tox_ao = gr.Markdown(elem_classes=["ai-output"])
                are_tox_ai.click(fn=lambda m, c: app.are_ai(c, m), inputs=[ai_model_selector, are_tox_ctx], outputs=[are_tox_ao])

        # Tab 9 - ACL (Advanced Chemistry Layer) — external plugin
        with gr.Tab(t("tab_acl")):
            gr.Markdown(t("acl_desc"))
            with gr.Row():
                acl_enable = gr.Checkbox(value=False, label=t("acl_enable"))
                acl_btn = gr.Button(t("acl_run_btn"), variant="primary")
            acl_enable.change(fn=app.acl_set_enabled, inputs=[acl_enable])
            acl_status = gr.Textbox(label=t("acl_status"))
            acl_result = gr.Markdown(elem_classes=["ai-output"])
            acl_btn.click(fn=app.acl_run, outputs=[acl_status, acl_result])
            gr.Markdown("---")
            acl_ai_btn = gr.Button(t("ai_explain"), elem_classes=["ai-btn"], size="sm")
            acl_ai_out = gr.Markdown(elem_classes=["ai-output"])
            acl_ai_btn.click(fn=lambda m, r: app.acl_ai(r, m), inputs=[ai_model_selector, acl_result], outputs=[acl_ai_out])

        # Tab 10 - AI Analysis
        with gr.Tab(t("tab_ai")):
            with gr.Row():
                with gr.Column():
                    custom_prompt = gr.Textbox(label=t("custom_prompt"), lines=8)
                    analysis_type = gr.Radio([t("analysis_type_concept"), t("analysis_type_summary"), t("analysis_type_quantum")], label=t("analysis_type"), value=t("analysis_type_concept"))
                with gr.Column():
                    report_length = gr.Radio([t("report_short"), t("report_medium"), t("report_long")], label=t("report_length"), value=t("report_medium"))
                    report_btn = gr.Button(t("report_btn"), elem_classes=["ai-btn"])
            analyze_btn = gr.Button(t("analyze_btn"), variant="primary")
            ai_analysis_status = gr.Textbox(label=t("status"))
            ai_analysis_result = gr.Markdown(elem_classes=["ai-output"])
            analyze_btn.click(fn=app.analyze_with_ollama, inputs=[ai_model_selector, analysis_type, custom_prompt], outputs=[ai_analysis_status, ai_analysis_result])
            report_btn.click(fn=lambda m, l: app.ai_generate_report_action(l[:1], m), inputs=[ai_model_selector, report_length], outputs=[ai_analysis_result])

        # Tab 11 - Export
        with gr.Tab(t("tab_export")):
            with gr.Row():
                export_format = gr.Radio(["GraphML", "JSON", "CSV", "PNG", "Quantum Report (JSON)"], label=t("export_format"), value="GraphML")
                export_btn = gr.Button(t("export_btn"), variant="primary")
            download_file = gr.File(label=t("download_file"))
            export_status = gr.Textbox(label=t("status"))
            export_btn.click(fn=lambda fmt: (lambda r: (r[1], r[0]))(app.export_network(fmt.replace("CSV", "CSV (节点+边)").replace("Quantum Report (JSON)", "量子分析报告 (JSON)"))),
                inputs=[export_format], outputs=[download_file, export_status])

        # Tab 12 - Health
        with gr.Tab(t("tab_health")):
            health_btn = gr.Button(t("health_btn"), variant="primary")
            health_result = gr.Textbox(label=t("health_result"), lines=20)
            health_btn.click(fn=app.run_health_check, outputs=[health_result])
            gr.Markdown("---")
            with gr.Row():
                cache_clear_btn = gr.Button(t("cache_clear_btn"))
                cache_status = gr.Textbox(label=t("cache_stats"), interactive=False)
            def clear_cache():
                app.global_ai.cache.clear()
                return t("cache_cleared")
            cache_clear_btn.click(fn=clear_cache, outputs=[cache_status])

        # Tab 13 - Help
        with gr.Tab(t("tab_help")):
            gr.Markdown(t("help_content"))

        # Language switch
        def on_lang_switch(current_lang):
            new_lang = "en" if current_lang == "zh" else "zh"
            set_lang(new_lang)
            return new_lang, t("lang_switch", new_lang)
        lang_btn.click(fn=on_lang_switch, inputs=[lang_state], outputs=[lang_state, lang_btn])

    return interface


if __name__ == "__main__":
    interface = create_interface()
    port = find_free_port(7860)
    print(f"🚀 ACN v7.1 starting: http://127.0.0.1:{port}")
    interface.launch(server_name="0.0.0.0", server_port=port, share=False, show_error=True, inbrowser=True)
