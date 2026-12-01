from .agent import Investigator
from .models import Embeddings, Ollama
from .store import KnowledgeStore
from .tools import ToolService
from .web import PublicDocs


def build_services(settings):
    llm = Ollama(settings)
    store = KnowledgeStore(settings, Embeddings(settings, llm))
    return llm, store


def investigator(settings, llm, store, repo=None):
    return Investigator(settings, llm, ToolService(store, settings, repo, PublicDocs(settings)))
