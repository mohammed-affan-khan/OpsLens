# Five-minute management demonstration

## Rehearse before presenting

Complete `doctor`, run real evaluation for at least three questions, and inspect every
answer's citations. Download models beforehand. Index the sample documents and Bonobo;
do not wait for indexing during the five-minute presentation. CPU inference may take
longer than the presentation budget: pre-run the scenarios in separate browser tabs,
then show the completed traces and run one short question live. Do not describe a saved
result as a live run. Use only public/synthetic material in screenshots.

For Demo 1, obtain a small permitted Teradata Data Mover document with a text layer and
index it using the procedure in `teradata_setup.md`. No Teradata text is redistributed
in this package. If you cannot obtain it, use the synthetic operations manual and call
it a synthetic demonstration; do not relabel it as Teradata documentation.

## 0:00–0:30 — Problem and solution

“Engineers often have to connect documentation, configuration and code while investigating
a problem. OpsLens makes these sources searchable locally and lets one bounded agent choose
read-only investigation tools. Every answer comes with source evidence for review.”

Show the local model selection and disabled public-page access. Explain that paid APIs
and cloud credentials are not required.

## 0:30–1:40 — Demo 1: document RAG

Select **Standard RAG** and ask a question covered by your indexed Teradata document,
for example “What is the documented purpose of the restart command?” For the bundled
synthetic fallback ask “What is the default retry policy?”

Show the retrieved section, page/version where available, and answer citation. Explain:
“The application retrieves source text at question time and sends that evidence to the
local model. This is RAG; the model's pretraining is not treated as the document source.”

Do not claim the application independently proved the answer true. Show how to check it.

## 1:40–3:20 — Demo 2: agentic troubleshooting

Select **synthetic-etl**, use **Agentic AI**, and ask:

> A job repeatedly fails with TransientError. Investigate the retry limit in the operations documentation and show where retry exhaustion is implemented in code.

Expand the execution panel. Show the selected troubleshooting skill, model, tools and
their order. Show both document and code evidence. Explain:
“LangGraph controls state and limits. The model chooses which permitted tool to call next
from the results already observed. A skill describes an investigation approach; a tool is
the executable operation. The standard RAG path has only one fixed retrieval.”

The live model may choose a different valid sequence on a different machine. If it stops
too early, report that openly. Ask a more specific follow-up or try a larger locally
available model. Never claim a multi-step investigation if the displayed trace has one call.

## 3:20–4:35 — Demo 3: public repository intelligence

Select **bonobo** and ask:

> Explain how NodeExecutionContext.step handles failures. Identify the implementation and show candidate callers.

Show `bonobo/execution/contexts/node.py`, the actual line range, and the candidate call
references. At the bundled commit, `step` has distinct exception branches; verify the
model's explanation against the displayed code. Broaden with “Explain how this framework
executes a job and handles failures” only after the focused case works reliably.

Explain that no uploaded code is executed and the same analyzer accepts another
authorized local repository ZIP. Bonobo is not presented as a Data Mover integration.

## 4:35–5:00 — Trade-offs and next steps

“This is a local MVP with tested software boundaries. Citation IDs and supporting quotes
are checked, but model interpretation still needs review. Static call relationships are
approximate. My next step is real-model evaluation on approved hardware, followed by
access controls and production hardening if a business use case warrants it.”

Optional cross-source follow-up: compare the **synthetic** version 2 retry proposal with
the synthetic version 1 code. The correct distinction is that a proposal is not an
implemented release. Do not imply the synthetic repo implements Teradata Data Mover.
