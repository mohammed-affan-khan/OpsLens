# Security boundaries and future AFW testing

## Implemented controls

| Boundary | Control |
|---|---|
| Inference | Literal loopback Ollama endpoint only; cloud/remote-style model names refused; no paid client |
| Repository execution | ZIP contents are decoded and parsed, never imported, installed or executed |
| File access | Tools read exact paths from the selected validated snapshot; no arbitrary host filesystem tool |
| Archive safety | Traversal, absolute/Windows-unsafe paths, symlinks, special entries, encryption, duplicate/case-colliding paths, excessive sizes and suspicious ratios rejected |
| Secret reduction | Common secret filenames/directories and assignment-like secret patterns excluded |
| Source separation | Separate Chroma collections; repository search is scoped to the selected label |
| Live web | Off by default; exact approved URLs; exact trusted domains; public DNS addresses; validated IP pinning with TLS hostname verification; redirects refused |
| Web policy | Robots and indexing directives checked; size/time bounds; no credentials, browser or JS bypass |
| Agent capability | Read-only tool registry and schema validation; no model-generated code execution |
| Instruction boundary | Local curated skills trusted; document/code content treated as untrusted evidence |
| Logs | Operational metadata only; no prompts, snippets, file paths, tool arguments or hidden reasoning |
| UI | Loopback binding, Streamlit telemetry disabled, conversation reset on repository change |

Public pages can only be added by the user's explicit ingestion action. Agent-initiated
live fetches are restricted to configured exact URLs. Query strings are blocked to reduce
data exfiltration through requests. Code contents are never sent to an external inference
service by this application. The optional setup downloader accesses a fixed public archive.

## Limitations that remain

This is a single-user application without authentication, document-level authorization,
encrypted storage, a hardened parser sandbox or enterprise audit controls. Other users
or software with access to the machine/data directory may read the stored text and vectors.
Chroma, catalog, embedding cache and evidence all belong inside the approved data boundary.
“Local” does not automatically mean confidential, compliant, approved or immune to malware.

Filename/pattern secret exclusion is best effort and will both miss some secrets and
skip some harmless examples. Review/sanitize repositories before upload. PDFs and DOCX
parsers run in-process; upload and expanded-size limits are not a comprehensive defense
against hostile parser exploits or CPU/memory exhaustion. Use only authorized, reasonably
trusted documents for this MVP. Add process isolation before serving arbitrary uploads.

Prompt injection is mitigated through read-only capability limits and instruction
separation. A model may still misinterpret malicious source content or produce misleading
claims. Quote existence checks do not prove entailment. The deterministic injection test
proves that a forbidden tool cannot run; it does not certify any local model's judgment.

The run deadline is cooperative between steps; a running local parser or embedding call
may finish after the nominal deadline. Strong cancellation requires worker processes.
Public URL DNS resolution uses OS facilities and may take longer than socket timeouts.
Corporate proxies and TLS inspection may make the pinned HTTPS loader unusable; it does
not bypass them or disable certificate verification. Use an approved local-file path.

No complete Python runtime call graph is claimed. Methods, aliases, decorators, dynamic
imports and reflection can defeat simple static resolution. Non-Python code/configuration
is searchable text with line locations, not an executable semantic analysis.

## Authorized office-laptop AFW procedure

1. Obtain organizational approval for the application, model licenses, local LLM use,
   dependency installation, storage location, source scope and any generated outputs.
   If processing is prohibited, stop; do not work around that decision.
2. Transfer only this clean application package and approved models/dependencies through
   your organization's approved process. Do not upload AFW source to ChatGPT or GitHub.
3. Use a dedicated directory, for example:
   ```powershell
   $env:OPSLENS_DATA_DIR = "C:\ApprovedStorage\OpsLens-AFW"
   $env:OPSLENS_OFFLINE = "true"
   ```
4. Restart Ollama with cloud features disabled. Keep both services on loopback. Verify
   telemetry configuration and, where required, have IT enforce network egress controls.
   Setting an app environment variable does not replace network verification.
5. Review the authorized ZIP for credentials, production extracts, certificates, personal
   information and unnecessary binaries. Upload only the approved subset through the
   **local** OpsLens page and use an AFW-specific label.
6. Review skipped files. Confirm that critical source files were not omitted because of
   size, encoding, syntax or secret-pattern filters. The snapshot will be incomplete if
   they were; do not infer absence of a feature from an incomplete corpus.
7. Begin with navigation: locate a known function, read its range, verify it against the
   approved source. Then try architecture, error handling and change-impact questions.
8. Compare every important claim with actual code. Static impact results are candidates,
   not a safe change plan. Do not execute suggested commands without normal review.
9. Keep indexes, logs, answers and screenshots in approved storage. Never reuse the AFW
   data directory for public demonstrations. Clear the browser conversation when done.
10. Follow company retention/deletion policy. Removing `data/` does not wipe backups,
    browser state or operating-system copies; do not claim secure erasure from ordinary deletion.

## Production work still required

Add authentication and authorization; source-level ACLs carried into every retrieval;
encrypted approved storage; secrets handling and content scanning; isolated ingestion
workers with hard limits; queued indexing and crash recovery testing; model-serving
capacity controls; trace redaction and retention; versioned evaluation sets with human
groundedness review; monitored regressions; deployment/change governance and incident
response. Those are future requirements, not present MVP capabilities.
