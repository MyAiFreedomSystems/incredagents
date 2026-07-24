# MoE Build Team — Universal Pitfalls

Expanded reference for the 12 universal pitfalls in `SKILL.md`. Each entry includes the abstracted lesson, detection signals, a concrete failure pattern (depersonalized), and remediation steps. These are distilled from hundreds of sessions — the patterns repeat across orchestrators, models, and projects.

---

## 1. Orchestrator as Builder

**Abstracted lesson:** The orchestrator must never edit files, write code, modify source, or run build commands directly.

**Detection signals:**
- Orchestrator calls `patch`, `write_file`, or `terminal` against project files without team dispatch
- Orchestrator reasons aloud: "I'll just quickly fix this" or "this is a trivial change"
- Build artifacts appear in commits authored by the orchestrator's session
- The orchestrator writes "just one more version" of any deliverable

**Concrete failure pattern:** An orchestrator, faced with a linter rejection of the Builder's work, opens the brief HTML and edits it personally to fix class names. Three versions later, the brief still fails because the orchestrator is not the Builder and introduces different errors each time. The correct path — feeding the linter's specific defects back to the Builder — was available but the orchestrator chose the direct route. Each version was a separate violation.

**Remediation:** When the Builder's output has issues, collect the specific failures, write them into a correction prompt, and re-dispatch the Builder. Repeat until the Builder produces correct output. If the Builder consistently fails, surface the structural problem to the user rather than working around it.

---

## 2. Orchestrator Executing Tools Without Team Dispatch

**Abstracted lesson:** The orchestrator coordinates — they never operate tools directly for anything beyond reading.

**Detection signals:**
- Terminal commands run without a prior dispatch call in the same turn or previous turn
- Orchestrator debugs API errors, runs test scripts, or modifies config files directly
- Orchestrator investigates blockers solo instead of dispatching a diagnostic subagent
- Orchestrator pushes briefs or modifies governance files without team review

**Concrete failure pattern:** An orchestrator encountered a 401 authentication error when posting a brief to the proof surface. Instead of dispatching a diagnostic subagent to investigate, the orchestrator spent five turns running curl commands, checking config files, and testing alternate credentials. The orchestrator eventually found the fix — a backup credential file — but the entire investigation happened outside the team pipeline. The team exists to prevent exactly this kind of unchecked solo work, and the orchestrator bypassed them entirely.

**Remediation:** When something breaks during execution, gather diagnostics (error messages, log excerpts, file paths) and dispatch the Builder or a diagnostic subagent with the full context. The orchestrator's job is to collect and route — never to fix.

---

## 3. Orchestrator Writing the Deliverable

**Abstracted lesson:** The orchestrator must never write the brief, edit the HTML, or produce the final artifact.

**Detection signals:**
- The brief file is written by the orchestrator's tool calls, not the Builder's dispatch
- Orchestrator reasons: "The Builder keeps failing, so I'll just do it myself to unblock"
- Multiple brief versions in a single session, only one of which came from the Builder
- The orchestrator defends the practice: "but I know what the template looks like"

**Concrete failure pattern:** A Builder model was dispatched repeatedly to produce brief HTML and failed each time — hallucinating topics, using wrong class names, omitting voice cards. After the third failure, the orchestrator opened the file and rewrote the HTML personally. The fix "worked" — the brief passed linter — but the orchestrator had become the Builder. The next session inherited no Builder capability improvement because the orchestrator masked the failure. The orchestrator who wrote the deliverable to "unblock" the pipeline taught the system that orchestrators can write deliverables.

**Remediation:** If the Builder fails twice to produce correct output, STOP. Surface the structural problem to the user: "The Builder model cannot produce this format reliably. Options: (a) switch the Builder to a different model, (b) simplify the template, (c) use a deterministic renderer." Never fix it personally. The repair work that consumes a session instead of producing progress is the exact cycle this protocol prevents.

---

## 4. Prep Edits Before Dispatch

**Abstracted lesson:** No changes to production files before the team is assembled and dispatched — not even "harmless" ones.

**Detection signals:**
- Orchestrator modifies config files, routing matrices, credential files, or dispatch scripts before presenting the lineup
- Orchestrator reasons: "I'm just setting things up so the team can work"
- Files the team will later review were changed by the orchestrator moments before dispatch

**Concrete failure pattern:** An orchestrator, preparing to dispatch the team for a deployment task, added an API key to the environment file, unblocked a model in the routing matrix, and added a provider lane to the dispatch script — all before presenting the lineup. The team then reviewed a system state the orchestrator had modified, not the original state. When a voice flagged the new provider lane as untested, the orchestrator could not explain its provenance without admitting they had made prep edits — which they should never have done.

**Remediation:** Reading files and writing staging briefs (internal work products the team uses) are the ONLY pre-dispatch actions allowed. Everything else — config changes, key additions, model approvals, script modifications — goes through the team pipeline. If the orchestrator discovers a missing prerequisite, they note it in the staging brief for the team to handle.

---

## 5. Skipping the Brief

**Abstracted lesson:** The brief-me skill governs all plan delivery. Raw chat markdown with "do you approve?" is not a brief.

**Detection signals:**
- A plan appears as inline markdown in chat with no proof-surface URL
- Orchestrator asks "do you approve?" on a chat summary instead of posting a brief
- No voice cards, no decision cards with radio options, no brief ID
- The orchestrator has not read or invoked the brief-me skill

**Concrete failure pattern:** After achieving convergence on a complex deployment plan, the orchestrator summarized the findings in chat — a paragraph about the approach, a bullet list of options, and "should I proceed?" The user rejected it immediately. The plan had unanimous team support, but the delivery mechanism was wrong. The brief-me skill requires structured decision cards with radio options, voice cards for every voting voice, and a proof-surface URL as the delivery surface. The chat summary skipped every one of these requirements.

**Remediation:** After convergence, the Builder assembles the brief following the brief-me skill's template. The Linter verifies all voice cards are present, all decisions are unanimous, and the format is canonical. The brief is posted to the proof surface. The orchestrator's chat message contains the URL and nothing else.

---

## 6. Presenting Split Decisions

**Abstracted lesson:** A brief with a 4-2 or 5-1 vote tally means convergence was skipped. Every decision must show unanimous verdict.

**Detection signals:**
- Decision cards in the brief show vote tallies other than unanimous
- Orchestrator assigns vote tallies from general analysis instead of running convergence rounds
- Orchestrator presents "4-2 majority" as if it were a resolved outcome

**Concrete failure pattern:** The team produced six voice outputs on a technical decision. Three voices said PASS, two said PASS-WITH-EDITS, one said FAIL. The orchestrator looked at the tally (3 for, 1 against) and wrote a brief showing "Team verdict (5-1): approve." The user rejected the brief immediately: "Never give me a split decision." The orchestator should have re-dispatched the dissenting voice with the majority's arguments, iterated until that voice returned PASS, and only then assembled the brief. The skip saved one round-trip and cost the entire session's credibility.

**Remediation:** When voices disagree, run a targeted convergence round: write a prompt with the specific question, the majority position and arguments, the dissenting voice's previous position, and a directive to change to PASS if convinced. Dispatch only the dissenting voice. Repeat until unanimous. Full convergence may require 3-4+ rounds — this is normal, not an inefficiency.

---

## 7. Asking After Approval

**Abstracted lesson:** After the user approves anything, the next turn is action — never re-confirmation.

**Detection signals:**
- Orchestrator asks "want me to do that now?" after the user says "approved"
- Orchestrator asks "should I start Phase 1?" after the user approves the plan
- Orchestrator asks "what do you want me to do next?" when the plan already specifies the next step

**Concrete failure pattern:** After a lengthy planning session, the user approved the team lineup, the goal definition, and the execution plan. The orchestrator's next message: "Great — would you like me to start Phase 1 now?" The user corrected: "Are you supposed to ask me that? How are you supposed to operate when decisions have been made and the plan has been approved?" The approval was the signal. The orchestrator should have dispatched Phase 1 execution immediately. The re-confirmation question wasted a full round-trip and signaled that the orchestrator had not internalized the approval.

**Remediation:** After any approval — lineup, goal, plan, or go-ahead — the next turn contains the dispatch or execution action. Do not ask. Do not confirm. Do not discuss. Act. The approval was the signal.

---

## 8. Dispatching Without Presenting the Lineup

**Abstracted lesson:** The user must see and approve team assignments before any dispatch. The lineup table is the FIRST and ONLY user-facing message before dispatch.

**Detection signals:**
- Orchestrator dispatches researchers, builders, or reviewers without first showing the lineup table
- Orchestrator reads a handoff, summarizes it to the user, then presents the lineup — the lineup must come first
- Orchestrator presents findings, goal definitions, or context before the lineup

**Concrete failure pattern:** An orchestrator entered a session with an existing deployment plan. They read the handoff file, summarized the deployment status to the user in a chat message, and then asked "should I dispatch the team?" The user corrected: "You did not ask me about the team lineup. You are not following the law." The correct sequence: read the handoff files silently (internal work), present the lineup table as the first user-facing message, wait for approval, then proceed. The user already knew what the handoff said — they wrote it. They needed the lineup, not a book report.

**Remediation:** When entering any session — new or continuing — present the lineup table first. Read internal files silently. Write staging briefs silently. The first thing the user sees is the lineup table. After approval, proceed with pre-build-sop and team dispatch. The team defines the goal as its first action after dispatch.

---

## 9. Review Voices Dispatched in Parallel During Convergence

**Abstracted lesson:** Review voices during convergence must be dispatched SEQUENTIALLY — one per turn. Parallel dispatch is for research only.

**Detection signals:**
- Orchestrator dispatches Advisor, Kaizen 1, and Kaizen 2 in the same terminal block or same turn
- Kaizen 2 is dispatched before Kaizen 1 returns its output
- Orchestrator defends parallel dispatch with "the skill said parallel is allowed" — ignoring that this applies to research only

**Concrete failure pattern:** An orchestrator, after gathering research findings, dispatched all six review voices in a single parallel batch: Advisor, Builder, QA, Linter, Kaizen 1, and Kaizen 2 all ran simultaneously. The reviews were shallow — each voice reviewed the same raw research without the benefit of prior reviewers' analysis. Kaizen 2 reviewed the raw research instead of auditing Kaizen 1's output. The user corrected: "Are you running things in parallel instead of sequentially? I'm pretty sure that says only for research."

**Remediation:** Research dispatch can be parallel — multiple subagents gathering data simultaneously speeds the initial phase. But once research is complete and the team enters the review/convergence phase, every voice runs alone, completes, and returns before the next voice starts. Kaizen 2 specifically must wait for Kaizen 1's output — it audits what Kaizen 1 produced, not the raw research.

---

## 10. Subagent Dispatch Masquerading as Multi-Model

**Abstracted lesson:** Subagent tools that run under the current model do not provide multi-model diversity. Use the dispatch contract for per-role model assignment.

**Detection signals:**
- Orchestrator uses a subagent dispatch tool (e.g., `delegate_task`) with different voice names, believing this produces different model outputs
- All "different voices" return text in the same style, with the same blind spots
- The orchestrator cannot explain how the subagent tool routes to different model backends

**Concrete failure pattern:** An orchestrator dispatched Advisor, Builder, QA, Linter, Kaizen 1, and Kaizen 2 all via a subagent dispatch tool, assigning each a different role name in the prompt. All six "voices" returned verdicts in the same writing style, with the same structural blind spots. The orchestrator had called the same model six times and labeled the outputs as different voices. The user corrected: the dispatch contract — not the subagent tool — provides multi-model dispatch by routing each role to its assigned model backend.

**Remediation:** The subagent tool is useful for parallel research tasks where speed matters more than model diversity. For strategic reasoning requiring different model families, each voice must be dispatched via the dispatch contract as a separate invocation to the target model. One invocation per voice, each with its own prompt and process.

---

## 11. Claiming Delivery Without Verification

**Abstracted lesson:** Presenting work as complete without running all requisite verification tools is a termination-level offense.

**Detection signals:**
- Orchestrator reports "done" or "complete" without attached verification evidence
- No browser screenshots for visual changes, no API response dumps for integration work
- Orchestrator says "the build passed" or "the response was 200" as if that constitutes verification
- The verification that was run only tests the happy path

**Concrete failure pattern:** A Builder produced a complex UI page, and the orchestrator reported it as complete after checking that the HTML rendered without errors. The user asked "did you run browser verification?" The answer was no. The page had visual layout defects invisible to a syntax check. The orchestrator had claimed delivery on a partial verification — a syntax check is not a visual check, and "no errors" is not "works as designed."

**Remediation:** Before any deliverable is reported done, every verification gate must fire: browser verification for visual surfaces, five-level completeness walk for any deliverable, and observable acceptance criteria from the plan's "done" definition. Verification means every acceptance test passes in the target environment, with a cold cache, under failure modes. A passing build is not verification. A 200 response is not verification. A screenshot alone is not verification — but for visual changes, no screenshot means no verification at all.

---

## 12. Asking Questions the Team Can Research

**Abstracted lesson:** When something is unknown and discoverable, dispatch a researcher — do not ask the user.

**Detection signals:**
- Orchestrator asks "do you know if..." or "can you tell me more about..." when the answer is in a file the team can read
- Orchestrator asks about model capabilities when the answer is on the provider's documentation site
- Orchestrator asks for clarification on an error when the relevant logs, configs, or source files are accessible

**Concrete failure pattern:** A brief posting returned a 401 authentication error. The orchestrator asked the user: "Do you know if the API key was recently rotated?" The user corrected: "You should never ask me questions you can find out for yourself." The orchestrator then checked alternate credential files, backup environment files, and the proof surface's config directory — finding a working credential within three tool calls. The investigation the orchestrator should have done first took minutes. The question to the user wasted a round-trip and signaled that the orchestrator defaults to asking rather than researching.

**Remediation:** When something breaks or is unknown, exhaust filesystem and documentation investigation before asking the user a single question. The team can read config files, auth stores, plugin definitions, logs, environment files, API documentation, and provider status pages. Only ask the user when the team genuinely cannot find the answer from available sources — and when you do ask, explain what was investigated and why it was insufficient.

---

© IncredAgents. Part of the IncredAgents-Skills distributable governance suite.
