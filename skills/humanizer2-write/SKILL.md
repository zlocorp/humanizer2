---
name: humanizer2-write
description: Use when the user explicitly requests humanizer2-write to create new prose, including drafts with a hard word limit.
license: GPL-3.0-only
disable-model-invocation: true
---

# humanizer2 write

<!-- Copyright (c) 2026 zlocorp. SPDX-License-Identifier: GPL-3.0-only -->

Read `../humanizer2/SKILL.md`, resolved from this skill's directory, and follow its shared rules with the Write operation. If the shared skill is unavailable, stop and explain that this mode requires the humanizer2 skill installed alongside it.

### Hard length limit

Build a new short sentence around each fact. Permission to shorten includes permission to change the source syntax. When a switch caused a loss, keep **what changed and what was lost**. Keep the author's planned work, its pace and the reader's action.

Source: «Когда мы перешли на другую программу, исчезли пометки. Буду потихоньку заносить их снова. Если заметите пропуск, пожалуйста, сообщите мне».
Compact draft: «Смена программы стёрла пометки. Буду понемногу возвращать их. О пропусках сообщите».
The draft is 11 words. Treat «буду понемногу» as a factual commitment when the source specifies both intention and pace. Save words elsewhere first, for example in a greeting or a repeated reference to the speaker. The reader should recover the cause, loss, planned action, pace and contact. If the source names two things that were affected, preserve both. “After the move” alone would lose what actually changed.

For a closure notice, keep what closed as well as the concrete fault. “Hall closed after roof leak. Staff inspect Monday. Check website for reopening news.” uses 13 words. Do not lose the closure or the update channel while shortening.

Before the first answer, check the exact draft. With a local shell, resolve [check-text.awk](../humanizer2/scripts/check-text.awk) from this SKILL.md and call `awk -f "<resolved path>" N 'anchor1|anchor2|…' 'short complete draft'`. Choose literal words or stems from the candidate identifying each required fact. For the Russian example the anchors are `программ|стёрла|пометки|буду|понемногу|возвращать|сообщите`. Count the document alone, including the final wording of the request to the reader. If it exceeds N, shorten another phrase and rerun. Send the wording that passed. Check meaning separately; use the requested convention or unit when it differs. If the tool is unavailable or reports incompatible UTF-8 support, use another local counter or number the words of the compact final draft privately. If mandatory facts cannot fit, report the conflict when the answer format permits.
