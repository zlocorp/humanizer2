---
name: humanizer2-write
description: Use when the user explicitly requests humanizer2-write to create new prose, including drafts with a hard word limit.
license: GPL-3.0-only
disable-model-invocation: true
---

# humanizer2 write

<!-- Copyright (c) 2026 zlocorp. SPDX-License-Identifier: GPL-3.0-only -->

Read `../humanizer2/SKILL.md`, resolved from this skill's directory, and follow its shared rules with the Write operation. If the shared skill is unavailable, stop and explain that this mode requires the humanizer2 skill installed alongside it.

### Writing to a hard word limit

Build up from the shortest complete draft. Start with the indispensable detail from each fact, then add just enough words for a natural sentence. “After we switched to a different supplier” can become “After switching suppliers”. Keep the specific cause. An intention to keep working must still read as ongoing work.

For a short answer, draft **two complete versions**. Make the second one substantially shorter. Before answering, use a local counter to select the shortest version that fits. For one paragraph counted by spaces, set `n` to the user's maximum and pass each draft as a safely quoted literal argument:

```sh
printf '%s\n' 'Storms delayed trains. Check departure boards.' 'Storms delayed trains. Check the station boards for updates.' |
  awk -v n=6 'NF && NF <= n && (!best || NF < best) {best=NF; text=$0} END {if (best) print text; else {print "Shorten both drafts and recount"; exit 1}}'
```

If both exceed the limit, shorten and run the check again. Send the wording the counter selected. On hosts without a counter, number the words of the shorter version privately. Respect the requested counting convention, count the whole passage for multiline text, and count characters for a character limit. If essential facts cannot fit, explain the conflict when the answer format permits.
