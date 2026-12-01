"""Run from the project directory: python -m streamlit run app.py"""

import streamlit as st

from opslens.config import ROOT, Settings, load_settings
from opslens.documents import load_document
from opslens.repository import read_repo_zip
from opslens.service import build_services, investigator
from opslens.web import PublicDocs

st.set_page_config(page_title="OpsLens | Local Engineering Intelligence", page_icon="◈", layout="wide")
st.title("◈ OpsLens")
st.caption("Technical knowledge · Troubleshooting · Code intelligence | Local inference")


@st.cache_resource
def resources(settings_json):
    return build_services(Settings.model_validate_json(settings_json))


def evidence_panel(items):
    for kind, title in [("document", "Documentation evidence"), ("code", "Code evidence")]:
        with st.expander(title):
            found = [e for e in items if e["meta"]["kind"] == kind]
            if not found:
                st.caption("No evidence of this type retrieved.")
            for e in found:
                m = e["meta"]
                label = m.get("path", m["name"])
                if m.get("start_line"):
                    label += f" · lines {m['start_line']}–{m['end_line']}"
                elif m.get("page"):
                    label += f" · page {m['page']}"
                st.text(label)
                st.caption(f"Section: {m.get('section', '')} | ID: {e['id']}")
                if m.get("source_url"):
                    st.link_button("Original documentation", m["source_url"])
                st.code(e["text"], language="python" if m.get("file_type") == ".py" else None)


settings = load_settings()
with st.sidebar:
    st.header("Workspace")
    mode = st.selectbox("Execution mode", ["Auto", "Standard RAG", "Agentic AI"])
    with st.expander("Local models"):
        small = st.text_input("Standard RAG model", settings.small_model)
        strong = st.text_input("Investigation model", settings.strong_model)
        st.caption("One model is enough. Embedding model changes require a new index directory.")
    live = st.toggle("Allow approved public pages", value=not settings.offline)
    st.caption("Keep this off for confidential work.")
try:
    settings = Settings(
        **{**settings.model_dump(), "small_model": small, "strong_model": strong, "offline": not live}
    )
    llm, store = resources(settings.model_dump_json())
except Exception as exc:
    st.error(f"Startup failed ({type(exc).__name__}). Check config/settings.yaml and the setup guide.")
    st.stop()

with st.sidebar:
    if st.button("Check Ollama"):
        try:
            names = llm.check()
            required = {settings.small_model, settings.strong_model, settings.embedding_model}
            missing = required - set(names)
            if missing:
                st.warning("Missing models: " + ", ".join(sorted(missing)))
            else:
                st.success("Required local models are available.")
        except Exception:
            st.error("Cannot reach Ollama. Start it, then run the doctor command in README.md.")
    with st.expander("Index documents", expanded=True):
        docs = st.file_uploader(
            "PDF, DOCX, Markdown or TXT", type=["pdf", "docx", "md", "txt"], accept_multiple_files=True
        )
        version = st.text_input("Document version (optional)")
        if st.button("Index / update documents", disabled=not docs):
            for doc in docs:
                try:
                    with st.spinner(f"Indexing {doc.name}"):
                        report = store.ingest(
                            load_document(doc.name, doc.getvalue(), version, limit_mb=settings.max_upload_mb)
                        )
                    st.success(
                        f"{doc.name}: {report['chunks']} chunks; {'unchanged' if report['unchanged'] else 'updated'}"
                    )
                except Exception as e:
                    st.error(
                        f"{doc.name}: {type(e).__name__}. Check text extraction, upload limits and Ollama."
                    )
    with st.expander("Add public documentation URL"):
        url = st.text_input("Exact public page URL")
        permitted = st.checkbox("I have checked the page's terms and have permission to index it")
        if st.button("Fetch and index page", disabled=not (url and permitted and live)):
            try:
                settings.approved_urls = list(set(settings.approved_urls + [url]))
                with st.spinner("Checking page access and extracting text"):
                    store.ingest(PublicDocs(settings).fetch(url))
                st.success("Page indexed. Add it to config approved_urls for future live agent retrieval.")
            except Exception as e:
                st.error(
                    str(e)
                    if isinstance(e, ValueError)
                    else f"Page unavailable ({type(e).__name__}). Use a permitted local PDF."
                )
    with st.expander("Index repository ZIP"):
        repo_file = st.file_uploader("Authorized source archive", type=["zip"])
        label = st.text_input("Repository label", value="public-demo")
        if st.button("Analyze / update ZIP", disabled=repo_file is None):
            try:
                with st.spinner("Validating archive, parsing source and indexing"):
                    parsed = read_repo_zip(repo_file.getvalue(), label, settings)
                    report = store.ingest_repo(label, parsed)
                st.success(f"{report['files']} files indexed; {report['skipped_files']} skipped.")
                if parsed["skipped"]:
                    st.text("Skipped: " + ", ".join(parsed["skipped"][:15]))
            except Exception as e:
                st.error(
                    str(e)
                    if isinstance(e, ValueError)
                    else f"Indexing failed ({type(e).__name__}). Check Ollama and archive limits."
                )
    repo_ids = store.repos()
    active_repo = st.selectbox(
        "Repository for this conversation", [None] + repo_ids, format_func=lambda x: x or "None"
    )
    if st.button("Load synthetic demo"):
        try:
            with st.spinner("Indexing synthetic examples"):
                for p in (ROOT / "sample_data/docs").glob("*.md"):
                    store.ingest(load_document(p.name, p.read_bytes()))
                data = (ROOT / "sample_data/synthetic-etl.zip").read_bytes()
                store.ingest_repo("synthetic-etl", read_repo_zip(data, "synthetic-etl", settings))
            st.success("Demo ready. Select synthetic-etl as the repository.")
            st.rerun()
        except Exception as e:
            st.error(
                f"Demo indexing failed ({type(e).__name__}). Start Ollama and download the embedding model."
            )
    with st.expander("Indexed sources"):
        sources = store.sources()
        st.caption(f"{len(sources)} source files · {sum(len(x['chunk_ids']) for x in sources)} chunks")
        st.dataframe(
            [{k: s.get(k, "") for k in ("name", "kind", "version", "repository")} for s in sources],
            hide_index=True,
        )
    if st.button("Clear conversation"):
        st.session_state.messages = []
        st.rerun()

if "messages" not in st.session_state:
    st.session_state.messages = []
scope = (str(settings.data_dir), active_repo)
if st.session_state.get("scope") != scope:
    st.session_state.messages = []
    st.session_state.scope = scope

if not st.session_state.messages:
    st.info(
        "Start with Load synthetic demo, select synthetic-etl, then ask a question. Real inference requires Ollama."
    )
    st.markdown(
        "**Try:** What is the retry limit? · Where is retry exhaustion implemented? · Compare the retry proposal with the code."
    )
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if "result" in message:
            r = message["result"]
            st.caption(f"{r['mode']} · {r['skill']} · {r['model']} · {r['elapsed_seconds']}s")
            with st.expander("Agent execution"):
                st.dataframe(r["trace"], hide_index=True)
                st.json(
                    {
                        "reported_model_usage": r["usage"],
                        "verified_source_references": r["verified_citations"],
                        "rejected_claims": r["dropped_claims"],
                    }
                )
                st.caption(
                    "Verified references and exact quotes do not guarantee that every claim is entailed."
                )
            evidence_panel(r["evidence"])

question = st.chat_input("Ask about your technical documents or selected repository…")
if question:
    prior = list(st.session_state.messages)
    st.session_state.messages.append({"role": "user", "content": question})
    try:
        with st.status("Investigating locally…", expanded=True) as status:
            st.write("Selecting a skill, retrieving evidence, and validating source references.")
            result = investigator(settings, llm, store, active_repo).run(question, mode, prior).as_dict()
            status.update(label="Investigation complete", state="complete")
        st.session_state.messages.append({"role": "assistant", "content": result["answer"], "result": result})
    except Exception as e:
        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": f"Investigation failed ({type(e).__name__}). Check local models and indexed sources.",
            }
        )
    st.rerun()
