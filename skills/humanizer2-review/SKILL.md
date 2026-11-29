---
name: humanizer2-review
description: Use when the user explicitly requests humanizer2-review to audit prose without editing it.
license: GPL-3.0-only
disable-model-invocation: true
---

# humanizer2 review

<!-- Copyright (c) 2026 zlocorp. SPDX-License-Identifier: GPL-3.0-only -->

Read `../humanizer2/SKILL.md`, resolved from this skill's directory, and follow its shared rules with the Audit operation. Report specific issues and suggested improvements without modifying files or rewriting the full text. If the shared skill is unavailable, stop and explain that this mode requires the humanizer2 skill installed alongside it.

## Review a whole document

Read each section before ranking findings. In each section, check the main prose and shorter text such as list entries, field values, and parenthetical notes. Read the nearby explanation before deciding whether a phrase leaves the reader without a needed action, criterion, or outcome.

For each finding, quote the original wording, give its location, explain what the reader cannot determine, and suggest a local replacement grounded in the text. If the text lacks the detail needed to make the replacement, say what needs clarification. Keep clear wording, useful examples, and intentional voice choices.

When the user asks for full coverage, report all supported findings by section, including those in short fields. When the user asks for highlights, prioritize the findings that most affect the reader. If coverage is partial, identify the sections reviewed.
