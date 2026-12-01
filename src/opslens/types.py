import json
from dataclasses import asdict, dataclass, field
from hashlib import sha256
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


def digest(text: str | bytes) -> str:
    return sha256(text.encode() if isinstance(text, str) else text).hexdigest()


@dataclass
class Chunk:
    id: str
    text: str
    meta: dict

    def evidence(self):
        return {"id": self.id, "text": self.text, "meta": self.meta}


def make_chunk(text: str, meta: dict, ordinal: int = 0) -> Chunk:
    meta = {**meta, "content_hash": digest(text)}
    key = json.dumps(meta, sort_keys=True, ensure_ascii=False) + f"|{ordinal}|{digest(text)}"
    cid = digest(key)[:24]
    return Chunk(cid, text, {**meta, "section_id": cid})


class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=1600)
    kind: Literal["confirmed", "hypothesis"] = "confirmed"
    evidence_id: str
    quote: str = Field(min_length=8, max_length=1000)


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    claims: list[Claim] = Field(default_factory=list, max_length=10)
    insufficient_evidence: bool = False


@dataclass
class RunResult:
    answer: str
    skill: str
    model: str
    mode: str
    evidence: list = field(default_factory=list)
    trace: list = field(default_factory=list)
    usage: list = field(default_factory=list)
    elapsed_seconds: float = 0
    verified_citations: int = 0
    dropped_claims: int = 0

    def as_dict(self):
        return asdict(self)
