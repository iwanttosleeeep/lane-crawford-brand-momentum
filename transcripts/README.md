# Project session archive — A, B, C, D and E

A voluntary, public provenance archive. Open the member's README first; it explains which records are conversations, execution evidence or curated summaries. The Blackboard submission uses one selected record per member.

| Member | Main purpose | Start here | Record type |
| --- | --- | --- | --- |
| A | Brand selection, Trends collection, project work, audit and release | [A/README.md](A/README.md) | Four source-derived conversations; execution metadata ledgers with raw results omitted. |
| B | Trends targets/baselines, Chronos/HK/CUSUM extension and C review | [B/README.md](B/README.md) | Sanitized OpenCode session JSON with tool results/statuses, plus readable conversation. |
| C | CLIP/YOLO image features, handoffs and reviews of D/E/A | [C/README.md](C/README.md) | Selected conversation/execution transcript, five previews and text-only views. |
| D | OCR, monthly image integration and Instagram activity | [D/README.md](D/README.md) | Reconstructed Claude Code work record based on PR #5. Original session unavailable. |
| E | Multimodal forecasting, evaluation and review fixes | [E/README.md](E/README.md) | Curated work record; original raw session not supplied. |

## File naming

Each record uses `<member>_<purpose>_<record-type>.<extension>` inside `transcripts/<member>/`. The member prefix is retained so downloaded files remain identifiable outside their folder.

- `*_conversation.md`: readable user/assistant text; tool outputs may be omitted as stated.
- `*_transcript.md`: conversation and execution records within a declared scope.
- `*_session.json`: structured session derivative; B's is sanitized, not an untouched original.
- `*_execution_ledger.jsonl`: execution/activity metadata; A's omits raw results.
- `*_work_record.md`: curated summary, explicitly distinguished from verbatim records.
- `<member>_export_manifest.json`: provenance, current exported-file hashes and omissions.
- `README.md`: per-member entry point. C's `parts/` files are previews of the same transcript, not additional sessions.

A/C source times and export cutoffs are documented per archive. C retains UTC+08:00 display; A/B use UTC. No dates or missing events are invented to make the exports uniform. Historical filenames/links inside quoted messages remain historical; current navigation links and manifests use the current filenames. E's supplied Markdown is preserved byte-for-byte under its new name.

## Privacy and interpretation

The current B public derivative removes personal home paths/email occurrences, reasoning, system/compaction/synthetic/idle records, attached-file metadata and nonessential account/location fields. It retains the original 334 tool parts, including all four error states, and documents redactions/omissions. The old raw file is removed from the current `docs/` Pages source. This does not purge prior Git history or cached copies. Raw sources and private attachments must remain outside new commits.

These records preserve historical plans, intermediate results and errors. They do not replace current code, frozen outputs, review findings or `AUDIT_RESOLUTION.md`. A transcript's assertion is not independent proof of execution or correctness. No analytical files are modified by this organization.

[Transcript check and resolution notes](SESSION_TRANSCRIPT_REVIEW.md) record the initial review and this follow-up. Run `python transcripts/tools/verify_session_archive.py` to check the original A/B/C/E manifests, import integrity, targeted privacy screening, navigation and analytical preservation. The scanner has stated pattern limits and is not a universal privacy certification.

This consolidated change includes the transcript-only contents supplied in PRs #26 (C), #27 (E) and #29 (A), with standardized filenames. Review the consolidated #29 version rather than separately merging the old C/E file layouts, which would reintroduce duplicate filenames. Their original branch commits are retained as source evidence in the manifests.
