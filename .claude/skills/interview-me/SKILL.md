---
name: interview-me
description: Pins down what a request actually needs before any idea, spec or code exists. Use when a request is missing who it serves, why, what "done" means or the binding constraint ("add a feature", "make it better", "deploy it"), or when the user says "interview me", "grill me" or "are we sure?".
---

# Interview Me

## Purpose

Close the gap between what is asked and what is actually needed, before a spec or code exists. Every request should trace to a project goal: a user outcome, a metric, a hypothesis, or a deliverable. A request that traces to none of these is a warning sign.

**Skip when:** the request is unambiguous (rename, fix a typo, rerun a job), the user asks for speed, or you can already predict the answers.
**Never run in non-interactive contexts** (CI, scheduled runs, loops). Flag the ambiguity as a blocker instead of guessing.

## Process

### 1. Hypothesize with a confidence number

Write your best one-sentence read of the request and an honest confidence. Below 70%, name what is missing.

```
HYPOTHESIS: You want an export button so analysts can pull weekly reports without asking engineering.
CONFIDENCE: ~55% (missing: who uses the export, and which format or destination counts as done)
```

### 2. Ask one question at a time, with a guess attached

```
Q:     Who uses this first, the analysts or their managers?
GUESS: Analysts. They are the ones currently filing requests to engineering.
```

Wait for the answer before the next question. Ask about these, in roughly this order:

1. **Goal served:** which user outcome, metric or hypothesis this moves
2. **Done:** what observable result proves it (a number, a passing test, an artifact, a user action)
3. **Constraint:** the binding limit (time, budget, tech, people), and what this work displaces
4. **Audience:** who will judge the result, and what they will ask about it

### 3. Probe convention answers

Watch for answers like "make it scalable", "production-grade", "best practice", or "the standard approach". Ask:

> "If you didn't have to justify this to anyone, what would you actually want?"

### 4. Restate the intent (5–7 lines)

```
- Outcome:      <one line>
- User:         <who benefits>
- Serves:       <goal / metric / hypothesis>
- Success:      <the observable result>
- Constraint:   <the binding limit and what it displaces>
- Out of scope: <what we are explicitly not doing>

Yes / no / refine?
```

"Out of scope" is required.

### 5. Confirm and stop

Only an explicit "yes" counts. For "sounds good", ask "anything to refine?" For "whatever you think", offer two concrete options and ask the user to pick.

On a yes: deliver the confirmed intent, offer next steps (save to `docs/intent/<topic>.md`, `idea-refine`, or `spec-driven-development`), and **end the turn**. Do not start downstream work.

## Stop rule

Stop interviewing when you can predict the user's reaction to your next three questions. If three rounds pass without your confidence rising, say so and ask whether something foundational is missing.

## Red flags

- Several questions in one message, or a question without a guess
- A spec, plan or code before an explicit yes
- A request that traces to no goal, accepted anyway
- Work that breaks the stated constraint, accepted without naming what it displaces
