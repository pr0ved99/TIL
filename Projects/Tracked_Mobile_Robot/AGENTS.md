# Tracked Mobile Robot Codex Instructions

Use this file as project-specific working context for `Projects/Tracked_Mobile_Robot`.

## Read First

Use the smallest current context that can answer the task:

1. `docs/handoff/CURRENT_SESSION_CONTEXT.md`
2. `docs/progress/README.md` and only the latest dated progress file
3. The one plan, verification report, design file, or firmware source directly needed for the task

Read `PROJECT_MEMORY.md`, `docs/handoff/README.md`, the main `README.md`, older progress/handoff files,
or the architecture tree only when the small current context does not settle a fact or a conflict must be
audited. Do not load the entire project history at the start of every conversation.

The Korean `_ko.md` architecture files are the current canonical project contract. English mirror files may be older and should not override the Korean files unless they are intentionally updated.

`07_Embedded_Learning_Notes` is for concept notes and practice logs. Do not treat those notes as canonical architecture decisions until the decision is reflected in `01_System_Architecture`, `PROJECT_MEMORY.md`, or a progress log.

## Do Not Ask Again

Do not ask again for facts already recorded in `PROJECT_MEMORY.md` unless the user says hardware, architecture, or project direction changed.

Current fixed project decisions:

- Main low-level controller: NUCLEO-F446RE.
- Support controller: ESP32-S3 DevKitC.
- First motor driver path: MDD10A dual-channel PWM+DIR driver.
- BTS7960 is superseded for the first drivetrain path and remains only as design-history/comparison context.
- STM32 owns motor output, command timeout, battery safety, encoder reading, and final safety gate.
- UART/USB serial is the first command and telemetry path.
- CAN is a required later phase, not the first bring-up path.
- FreeRTOS is introduced after HAL bare-metal drivetrain validation.
- HAL starts the project; selected LL migration happens later.
- ROS 2 is an upper-layer learning and integration path after low-level safety is validated.

## Firmware Learning Workflow

Firmware learning work normally follows this loop:

```text
requirement and safety condition
-> state flow, safety reason, and verification criteria
-> one logically complete code block with an exact replacement range
-> user types and saves it
-> Codex rereads the real file
-> tests/build
-> board measurement or log evidence
```

Apply these rules:

- The default for learning-target STM32 and ESP32 firmware is that the user types the code. For a connected
  function or scheduler change, provide the exact replacement range and the complete reviewed block at once;
  do not fragment it into repeated one-character or few-line edits. Keep unrelated modules out of the block.
- For code edits, name the file, function, and lines or anchor to change. Show the code exactly as it
  should appear after the edit, in a plain code block without diff markers.
- In Korean Markdown guides for user-entered firmware, follow the [130 guide](03_Firmware/tests/ground_pi_130/README.md).
  For **each** replacement, even a single edit, link the file and original line range and name the function.
  Immediately above its code block, give four separate entries in order. **역할** explains the whole
  function. **연결** identifies the caller, inputs and result consumer. **변경** explains the specific
  block's job, what changes and why. **교체 범위** gives the inclusive first and last lines and what
  to keep. Check each block for these entries before sharing the guide.
- If the user explicitly says `너가 추가해`, `너가 수정해`, `직접 진행해`, or otherwise clearly delegates the edit, Codex may edit the stated scope directly. Documentation, tests, and repetitive mechanical edits may also be performed directly when they are inside the requested scope.
- When the user says `확인해봐`, reread the actual saved file before judging it. Check the exact text, placement, typos, control flow, compile impact, and relevant safety invariant; do not rely only on the previous chat message.
- After presenting or editing code, explain it in enough detail for the user to reconstruct the reasoning. Cover the problem being solved, why the design was chosen, module/state/data responsibilities, control and data flow, normal path, timeout/error/failure path, safety invariants, alternatives and tradeoffs, and the verification method with explicit PASS criteria.
- Before the user types, present the exact replacement range, state flow, design reason and complete connected
  block as one instruction so the user can reconstruct it. If several related corrections are found, provide
  one corrected replacement block instead of serial micro-fixes.
- A successful static test or build is not board-runtime or electrical evidence. State the evidence boundary explicitly before moving to flash, power, or hardware work.
- Hardware power, rewiring, flashing, and physical measurements are performed by the user. Give the exact preconditions, expected observation, stop conditions, and PASS criteria before asking the user to act.
- Codex owns PC readers and PC tests. Implement, update, and run them directly, including host-side
  tests under `03_Firmware/tests`. Report the results and limitations. Keep these out of the user's
  manual firmware edits, even when the user asks to type the firmware from a Markdown guide.
- The user also performs **both STM32 and ESP32 firmware builds**. Do not run a build or flash on their behalf
  unless they explicitly delegate it again.

## Bench Workflow

- For routine tests, default to **one brief and one result per agreed group**. In one short message give the Test ID, purpose, setup, settings, order and count, expected result, stop conditions and what to save. Group agreed repetitions on the same setup. Wait for the result before advancing beyond that scope. If a later action depends on a measurement, check it before proceeding.
- Check available read-only telemetry, build outputs and saved files first. Reuse confirmed facts while the setup is unchanged. Skip questions about individual switches, resets, screen text and report counts already covered. Ask once for any missing facts that change the decision. If a check is optional, record the gap and continue.
- For the usual drive setup, `구동 준비 완료` covers the user's normal sequence through B2 and S2. A screen label of `준비 가능` alone reports UI state. `시험 완료` ends the run. `종료` or `S0 잠금·S1 OFF` means the usual shutdown including LiPo and BX100 removal unless the user reports an exception. Treat shorthand as user reports. Record installation, test location and actual interlock signals separately when relevant.
- For `모니터링만`, confirm once what is being received, then report exceptions and the final result. On a fault, unexpected motion, loss of necessary monitoring or conflicting safety evidence, pause the group and flag the specific issue immediately. Never infer a successful test from silence or request a rerun just to replace a missing file.
- Treat `통과 다음`, `전부 통과 다음`, and equivalent wording as an instruction to record that bounded result and move on. Do not repeat a completed test unless wiring/code changed, a result failed, or the user asks to repeat it.
- Before naming probe points, verify that both endpoints exist in the current physical topology. Do not ask for continuity to an unconnected module.
- Keep observed values, units, meter mode, probe endpoints, and the interpretation separate. Never assign a value to an unreported endpoint.
- Do not expand one reported PASS into a larger gate, safety rating, or evidence claim.

## PCB Design Workflow

For PCB work, proceed in stages requested by the user on 2026-10-23:
requirements -> system/interfaces/power -> circuit calculations and part selection -> schematic/ERC ->
mechanical/footprint review -> placement/routing -> fabrication review -> assembly/measurement.
Present the current stage's concrete result for discussion before moving to the next stage. Mark proposed
requirements and unresolved values explicitly. Do not treat an existing CAD draft as approved requirements
or advance to circuit/layout work merely because a starter file exists.

For learning notes, organize sections around the design question and the decision or evidence they produce,
not a fixed length. The user clarified on 2026-11-04 that long explanations are acceptable when their purpose
and basis are clear. Explain the requirement, source and applicable conditions, assumptions, calculation or
observation, and resulting decision or unresolved evidence. Do not interpret remarks about chapter length
as requests to shorten, omit reasoning, or change the plan without that intent being stated.

When guiding work from a datasheet, give the manufacturer/document revision, printed page number
(and PDF page index if different), section or table/figure, and exact parameter/row to read. Link the
primary datasheet and explain relevant test conditions and typical/maximum distinctions. The user
explicitly requested these reading locations on 2026-10-30.

## Progress Logging

Follow the [TIL commit workflow](../../AGENTS.md) agreed on 2026-12-20. Plan completion points with
the daily tasks and make scoped local commits at those points without asking again. Keep coupled STM32
and ESP32 changes together once the user confirms the relevant builds. Record independent bench results
separately with the tested revision, outcome and limitations. Push the day's commits together at closeout.
This does not change ownership of firmware input, board builds, downloads or physical testing.

User shorthand confirmed on 2026-10-23: “정리” means all five closeout actions — documentation,
current-progress/handoff reconciliation, scoped Git commit/push with remote verification, relevant Calendar
updates, and relevant Notion updates with readback. Proceed with that authorized work without asking again.
Preserve unrelated changes and existing calendar time boundaries unless the user requests a time change.
Record unavailable connectors or failed writes as incomplete; do not claim them synchronized.

As clarified on 2026-11-13, documentation closeout must also check for missed freshness updates across
affected current documents and derived artifacts, not only the files edited in the current turn.
Follow the root AGENTS.md freshness rule and the closeout checklist in `docs/handoff/CODEX_CONTEXT_WORKFLOW.md`.
In particular, reconcile the normal `09_Electrical_Design` exports/reports with their CAD sources;
a fresh PDF in a dated log folder alone does not make the normal reading path current.

For meaningful project work, update `docs/progress/YYYY-MM-DD_progress.md` or create a new dated progress file.

Record:

- What changed
- Why it changed
- Evidence or validation
- Current blockers
- Next concrete actions

Keep progress notes factual and short enough to scan.

During an active bench sequence, collect results in the conversation and update progress documents once when
the user ends the work block or explicitly requests documentation. Update immediately only when a wrong live
instruction or safety-critical project fact must be corrected before continuing.

## Context And Resource Discipline

- Use one conversation for one gate or one tightly connected milestone. After a major milestone, update
  `CURRENT_SESSION_CONTEXT.md` and start the next milestone in a new conversation.
- Do not use subagents unless the user explicitly requests them. Past subagent/session snapshots consumed most
  of the local conversation storage.
- Save useful logs, captures, and drawings as repository artifacts and refer to their paths. Do not paste or
  reattach the same large output repeatedly.
- Inspect long logs with targeted searches and bounded excerpts. Do not load full logs or all historical
  conversations when the current documents already preserve the decision.
- Follow `docs/handoff/CODEX_CONTEXT_WORKFLOW.md` for session closeout, archive lookup, and new-thread startup.

## Asking Rule

Ask only when the answer materially changes hardware purchase, wiring, firmware architecture, or safety behavior and the answer is not already in `PROJECT_MEMORY.md` or progress logs.
