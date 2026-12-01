from streamlit.testing.v1 import AppTest

from opslens.config import ROOT


def test_streamlit_boot_and_empty_question(tmp_path, monkeypatch):
    monkeypatch.setenv("OPSLENS_DATA_DIR", str(tmp_path / "ui"))
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=40).run()
    assert not at.exception
    assert at.title[0].value == "◈ OpsLens"
    at.selectbox[0].select("Standard RAG").run()
    at.chat_input[0].set_value("What is in an empty workspace?").run()
    assert not at.exception
    assert any("Insufficient" in x.value for x in at.markdown)
