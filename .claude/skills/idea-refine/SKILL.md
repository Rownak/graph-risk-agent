---
name: idea-refine
description: Turns a vague idea into one sharp, testable direction through brief divergent then convergent thinking. Use when an idea needs shaping or stress-testing before a spec ("add personalization", "make it smarter", "try a better model"), or on "ideate", "refine this idea", "stress-test my plan". Not for unclear intent (use interview-me) or a chosen direction (use spec-driven-development).
---

# Idea Refine

## Purpose

Find the simplest version of an idea that delivers real value within the project's constraints. Push toward fewer, sharper bets. Saying no is the main output.

## Process

### 1. Understand and expand

1. **Restate it** as one "How might we…" sentence tied to a user outcome, metric or hypothesis. Example: "How might we cut onboarding drop-off for first-time users by half?"
2. **Ask up to 3 sharpening questions**, one at a time: who it is for, what result counts as success, and what the constraint is (time, budget, tech).
3. **Generate 3–5 variations**, each with a one-line reason it exists. Use whichever lenses fit:
   - **Simplification:** the version that takes hours, not weeks
   - **Inversion:** test or build the opposite assumption
   - **Expert lens:** what a domain expert would check first
   - **Scale lens:** what changes at 100× the users or data
   - **Combination:** reuse something that already exists

If a codebase exists, read the relevant code, configs and docs first, and build the variations on what is already there.

### 2. Evaluate and converge

Group the ideas the user responds to into 1–2 directions. Score each one:

| Criterion | Question |
|---|---|
| Value | Who benefits, and how much? Is it a painkiller or a vitamin? |
| Evidence | Can we measure whether it worked, and how? |
| Feasibility | Does it fit the constraints, and what is the hardest part? |
| Cost | What does it push out of the current plan? |

Then name, for each direction: what you are betting is true, what would kill it, and what you are choosing to ignore.

Be honest. If an idea is weak or over-engineered for the constraints, say so plainly and kindly.

### 3. Sharpen and ship

Produce a one-pager:

```markdown
# <Idea name>

## Problem statement
How might we … (serves <goal>)

## Recommended direction
<2 short paragraphs: what and why>

## Assumptions to validate
- [ ] <assumption> — <cheapest way to test it>

## MVP scope
<What is in, its effort budget, and the evidence it will produce>

## Not doing (and why)
- <idea> — <reason>

## Open questions
- <question>
```

The "Not doing" list is required. Ask before saving it to `docs/ideas/<idea-name>.md`. When the direction is confirmed, hand off to `spec-driven-development` and end the turn.

## Red flags

- More than 5 variations, or variations with no reason behind them
- A direction that doesn't map to a goal, metric or user outcome
- No assumptions or "Not doing" list
- Jumping to the one-pager without the user reacting to the variations
- Ideas that depend on data, access or resources the project doesn't have
