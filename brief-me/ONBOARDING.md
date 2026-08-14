# brief-me — Onboarding

## What it does

`brief-me` is a slash-triggered skill that turns a team of six AI voices into one decision page. When the user types `/brief-me`, the agent dispatches six required voices — Researcher, Advisor, Kaizen 1, Kaizen 2, Linter, and Builder — converges them to a unanimous verdict on every question, renders the result into a single self-contained HTML brief (three-wide card grid, one clickable decision per card), and opens it on the user's screen. The user clicks one option per card (or writes their own answer in the "Other" box), presses the **Copy my answers** button, and pastes their picks back into the chat. No server, no upload, no account — the brief is a local file and the answers travel by clipboard.

## Install

Copy the whole `brief-me` folder into your agent's skills directory (for example `~/.hermes/skills/brief-me/`, or your runtime's equivalent skills path). The skill is a single folder — there is nothing to build, install, or configure.

## Files it ships with

- `SKILL.md` — the full skill: trigger, six-voice methodology, convergence rules, card invariants, and the local delivery flow.
- `brief-template.html` — the canonical brief template. The agent copies it and replaces only the words; the styles, card structure, and copy-answers script stay as they are.
- `assets/freedomaios-logo.png` — the masthead branding asset. The agent embeds it as base64 at render time so the delivered brief is one self-contained file. The logo links to https://incredagents.com.

## How to run it

1. Have a conversation that establishes what is being decided or researched.
2. Type `/brief-me`. No flags, no arguments.
3. The agent dispatches the six voices, converges them, renders the brief from `brief-template.html`, and opens it in your browser.
4. Pick an option on every decision card (or choose **Other** and write your own answer), click **Copy my answers**, and paste the text back into the chat.

Prerequisites: the runtime must be able to dispatch the six voices to real models (per your approved roster) and must be able to open a local file in a browser (`open` on macOS, `xdg-open` on Linux, `start` on Windows).

Full methodology, invariants, and pitfalls are in `SKILL.md`.
