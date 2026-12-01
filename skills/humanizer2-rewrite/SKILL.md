---
name: humanizer2-rewrite
description: Use when the user explicitly requests humanizer2-rewrite to rewrite or restructure existing prose.
license: GPL-3.0-only
disable-model-invocation: true
---

# humanizer2 rewrite

<!-- Copyright (c) 2026 zlocorp. SPDX-License-Identifier: GPL-3.0-only -->

Read `../humanizer2/SKILL.md`, resolved from this skill's directory, and follow its shared rules with the Rewrite operation. Reword or reorganize within the user's scope while preserving meaning and relevant facts. If the shared skill is unavailable, stop and explain that this mode requires the humanizer2 skill installed alongside it.

When rewriting product instructions, identify the edition in the **source text** and any edition the user explicitly asks to switch to. “For a US audience” changes only the prose style. In the absence of an explicit edition switch, carry the original edition phrase into the answer. Translate the phrase faithfully when changing languages.

Keep control names in the language and spelling of the user's screen. An English instruction for a German screen might read “Open Meine Daten and select **Speichern**.” Use the new labels when supplied for an explicitly requested edition.

Before returning the text, compare the edition in your answer with the source. If “In the UK edition” became “In the US edition” because the audience is American, restore “In the UK edition”. Check the same way for other markets.
