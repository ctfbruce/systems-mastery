# Algorithms · Recheck

**A diligent learner can reach intermediate independent problem solving and tackle selected advanced interview problems.** Getting there requires writing the chapter programs, testing unfamiliar inputs and defending the cost. This review used temporary profiles and synthetic submissions. It does not measure student outcomes.

## Entry and progression

The [recommended route](../../../progression_plan.py) now puts array parameters in C103 before A101 and wide sums in C106 before A103. In [A101](../../../lectures/algorithms/A101.md) two streams share a winner and a final reading. Appending the same pair makes only one winner change. That gives a beginner a concrete reason to track the growing run before learning the term *invariant*.

A small source of confusion remains. The chapter reads raw bytes and returns `0 0` for empty input. The paired repair reads integers and requires `-1 0`. Ask for predictions under both contracts before switching. Leave the 4,097 packet splits until after A102’s exhaustive checker.

## Two regressions closed

I repeated the [earlier audit](../algorithms.md) with GCC 15.2. A backwards rescan of every ledger interval used 7,555 block visits against a 2,048 limit. Restarting the replay search at every position, even stopping at the first match per position, used 50,928 against 16,384. Both returned correct answers on the failing inputs. These limits catch specific excess work. Counts vary by compiler and cannot establish a time bound.

Two **high-priority correctness gaps** survived those limits. I added [regression tests](../../../tests/test_algorithm_budget.py) and verified both fixes through Studio.

- **A103** — A solver that only moved the left boundary forward passed 7/7. For `5 6 -2` and requests `[1,3) [0,2) [1,2)` it gave `4 6 6`. Version 3 requires `4 11 6`. Both prefix and suffix tables passed 8/8.
- **A130** — Returning the shortest window at the first feasible ending passed 16/16. With five one-byte records from `0 1 1 2 3`, budget five and three sources required, the first match spans four records. The final three suffice. Version 3 rejects the early return. Two window strategies passed 17/17.

## Strength and limits of a pass

All 88 C solutions passed 1,050 checks. After fixing five unused-parameter errors, all 87 nonempty starters run and fail a check. One independent program starts blank. All 75 short answers and 17 quizzes accepted their keys and rejected one wrong answer apiece. All 179 skills have automatic checks, 87 with implementation credit. Read the contract closely. A101.5 still accepts compaction into a separate array. Ask the learner to repeat it in place.

**Medium priority for efficiency.** A linear search passed A106’s 53 insertion tests and failed its counted-probe exercise. A119 rejected naive recursion. An explicit stack enumerating every route passed 21/21. Count loop work there too. A120 offers stronger evidence of correctness. A different tie rule passed 24/24 and a truncated schedule failed.

**High priority for interview claims.** Only A106, A119 and A120 have graded delayed variants. Add a fresh graph implementation after A115’s three-vertex Dijkstra trace. Review callback failures and the 32 KiB memory calculation for [blind round six](../../../lectures/algorithms/rounds/06.md). All six timed rounds remain self-assessed.
