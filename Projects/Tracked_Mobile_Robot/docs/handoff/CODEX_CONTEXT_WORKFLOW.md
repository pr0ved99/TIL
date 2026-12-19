# Codex Context And Storage Workflow

## Purpose

Keep project continuity in small repository documents instead of relying on one long Codex conversation or
reloading archived session JSONL files.

## Session Start

1. Read `CURRENT_SESSION_CONTEXT.md`.
2. Read `../progress/README.md` and the latest progress file.
3. Read only the plan/report/source file needed for the current gate.
4. Run `git status --short -- Projects/Tracked_Mobile_Robot` and inspect the latest project commit.

Use `PROJECT_MEMORY.md`, older handoffs, and archived conversations only to resolve a missing fact or conflict.

## During Work

- Keep one gate or tightly connected milestone in one conversation.
- For connected firmware edits, the [firmware guide workflow](../../03_Firmware/tests/README.md#펌웨어-수정-안내서를-남기는-이유)
  describes how to keep the input instructions, test a temporary copy, and verify the user's saved source.
- Store logs, captures, PDFs, and diagrams as files, then discuss their paths and relevant excerpts.
- Do not attach the same image repeatedly. Do not paste complete build logs when the failing or measured section
  is enough.
- For bench work, state the goal once, give one action, wait for the result, and advance after `통과 다음`.
- Identify the day's tasks and completion criteria. At each completed task, record evidence and make a
  scoped local commit under the [TIL workflow](../../../../AGENTS.md). Keep unrelated edits out.

## Session Closeout

On 2026-10-23 the user explicitly defined “정리” as documentation, progress updates, Git updates,
Calendar updates, and Notion updates. Treat this shorthand as a request for all five actions within the
current work block. Do not ask again whether to perform those already requested actions. Preserve unrelated
changes, existing page children and calendar times; verify actual publication and report any incomplete part.

Before moving to a new conversation:

1. Update the dated progress/evidence documents once.
2. Replace the status and next action in `CURRENT_SESSION_CONTEXT.md`.
3. Update `docs/progress/README.md` and `docs/handoff/README.md` when their current pointer changed. Reconcile the project/app/domain READMEs, `PROJECT_MEMORY.md` and plan index when their current status or next action changed. Check for missed updates using the freshness checklist below; preserve dated historical evidence.
4. At daily closeout, commit remaining closeout changes, push the day's scoped commits together and
   verify the remote branch. Intermediate local commits do not trigger a push.
5. Update the relevant existing Notion project/tasks and Calendar events when closeout includes them; “정리” includes both. Read back the affected content/properties and preserve calendar start/end boundaries unless a change was requested.
6. Start the next conversation with `NEXT_SESSION_START_PROMPT.md`.

Freshness checklist, explicitly requested on 2026-11-13:

- Identify affected current guides beyond the edited files: project/domain READMEs, plans, architecture/interface contracts, inventory, verification status, portfolio, memory and resume prompts. Compare their claims and links with the current source evidence; use file lists and targeted searches instead of loading the entire history.
- Check the normal reading paths, especially `09_Electrical_Design/KiCAD/<project>/exports/` and `reports/`. Compare their source identity/content with current CAD. Refresh affected derived outputs or state why they remain pending. A dated log-folder export is insufficient if the default PDF/report remains stale.
- Preserve dated logs, historical PDFs and frozen audit copies. Label historical versus current applicability where needed. Keep proposed settings, source facts, user reports and unverified implementation/measurements distinct.
- Record what was checked, which omissions were corrected and what remains unverified or unsynchronized. Verify changed links and applicable source/output identity; when Notion/Calendar publication is included, read it back. Do not claim an exhaustive audit when only the affected scope was checked.

Use [firmware app/module overview](../../03_Firmware/README.md) to distinguish the last flashed app from compiled but unconnected modules.
Use [evidence capture guide](../verification/EVIDENCE_CAPTURE_GUIDE_ko.md) for source/build/flash identity, raw logs and observations. Missing past originals remain missing; documentation edits do not upgrade verification status.

## Conversation Archive

The raw archive is external to the repository:

- Archived JSONL: `D:\CodexSessionArchive\sessions`
- Text index: `D:\CodexSessionArchive\indexes\codex_text_index.sqlite`
- Index builder: `D:\CodexSessionArchive\index_codex_sessions.py`

The 2026-09-08 index covered 185 unique archived/local sessions and 51,249 JSONL messages plus 2,462
high-quality projected messages from the local thread database. It excluded 36 duplicate session copies and
large image/state lines. Some older archived Korean text already contains replacement characters; use the
dated repository documents created from those sessions as the authoritative record.

The project must remain usable when D: is disconnected. Do not make build, test, or documentation links depend
on the external index.

## Storage Snapshot And Policy

On 2026-09-08 Windows saw only the internal 256 GB NVMe and a 233 GB SanDisk USB drive mounted as D:.
The separate Ubuntu 500 GB SSD was not visible to Windows. C: had about 70.1 GB free; local Codex JSONL files
used about 2.68 GB. D: had about 49.8 GB free; the raw Codex archive used about 53.29 GB and the text index
about 95 MB.

Do not move or delete an active session while Codex is open. Future cleanup should close Codex, identify the
active rollout, hash-verify the archive copy, then remove only verified old local copies. Raw archive deletion
or deduplication is a separate storage-maintenance task.
