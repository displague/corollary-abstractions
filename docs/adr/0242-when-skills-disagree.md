# 0242. When skills disagree

December 31, 2026. Follows [0241](0241-one-shape-for-every-skill.md).

The idea was to compare what the skills offer and to ask the person when they
disagree. `ordinary.exe --compare` made that measurable before anything was built.
These are the final answers to questions already opened: the story, counting and
rates sets, the one-fact set, SVAMP and ASDiv-A.

| Who answered | The others | Right | Wrong |
|---|---|---|---|
| stories | offered nothing | 1566 | 232 |
| stories | disagreed | 10 | 6 |
| counting | offered nothing | 83 | 12 |
| counting | agreed | 73 | 1 |
| counting | disagreed, or saw two readings | 12 | 1 |
| rates | offered nothing | 121 | 0 |
| rates | agreed | 60 | 1 |
| rates | disagreed, or saw two readings | 15 | 0 |
| claims | offered nothing | 5 | 0 |
| claims | agreed | 13 | 0 |
| claims | disagreed, or saw two readings | 0 | 2 |

## What it says

- An answer two skills give is right 146 times in 148.
- Of 255 wrong answers, 244 came from a skill nobody else spoke beside. There was
  nothing to compare.
- Asking at every disagreement would take back 37 right answers to stop 9 wrong ones.
- The one place where asking might pay is where stories overrule counting: 4 right
  and 6 wrong. That is 10 cases in more than 2,000. A new author's few hundred
  messages would hold two or three, which can decide nothing.

## Decision

The order of precedence stays, and the session does not ask when skills disagree.
A rule chosen on ten opened cases would be fitted to them. `--compare` stays, so
the question can be asked again when a new skill speaks where only stories do now.

The gain is there: a second opinion on stories that does not come from the same
reader and the same practice. Better choosing between today's skills is not where
the wrong answers are.
