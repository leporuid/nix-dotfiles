---
name: cap-error-pattern-tracker
description: Universal diagnostic error pattern analyzer and remediation matrix across ANY student and cohort in junior high English (CAP and school midterms). Completely student-agnostic. Tracks individual and class-wide error distributions across syntactic, lexical, working memory, and distractor traps, and generates targeted drill sets. Use whenever analyzing exam mistakes, diagnosing test score drops, or generating remedial practice sets for any student.
---

# Universal CAP Error Pattern Tracker

A completely student-agnostic diagnostic tracking and remedial engine designed for Taiwan Junior High Comprehensive Assessment Program (CAP, 國中教育會考) and school midterm assessments. It maps raw student mistakes into underlying cognitive and linguistic breakdown categories across **any student, cohort, or class** without being tied to specific individuals.

## Summary

This skill is 100% universal and student-neutral. It translates surface test errors into deep pedagogical root causes across all junior high grade levels (Grades 7-9, Books 1-6). It dynamically adapts to whoever the active student is—whether 1-on-1 tutoring, paired sessions, or full classrooms—categorizing student mistakes into four primary error archetypes and prescribing targeted remedial drills without generic drill-and-kill.

## When to Use

  - Analyzing student exam papers, quiz results, or homework mistakes across **ANY** student or class group.
  - Diagnosing recurring error patterns when any student plateaus or struggles with specific question formats.
  - Converting a list of wrong question numbers into an actionable pedagogical feedback report for any learner.
  - Generating targeted, error-specific remediation worksheets based on verified student weak spots.
  - Tracking learning progression across multiple exam iterations to prevent regression for any student.

## Universal Scope & Student-Neutral Invariants

1.  **Zero Hardcoded Student Binding**:
      - This skill is never bound to any single student, gender, or tutoring venue.
      - It functions universally for individual learners, paired students, and entire school classes.
2.  **Context-Driven Adaptation**:
      - Ingests the specific test scope (e.g. Book 1-4 review, Book 5 Unit 4) and wrong question list provided in the turn.
      - Diagnoses based strictly on observable linguistic evidence and objective cognitive processing bottlenecks.

## The Four Core Error Archetypes (錯誤四象限診斷)

When any student answers a question incorrectly, map the error into one of the following root causes:

### 1. Structural Signal Blindness (結構信號忽視)

  - **Manifestation**: Missing explicit grammatical markers in the stem (e.g., failing to see `since` + point-in-time, ignoring `while` continuous background, confusing `who` vs. `which` based on antecedent, or misidentifying auxiliary helpers `be / have`).
  - **Pedagogical Root**: Student relies on subjective "sound-it-out" intuition rather than explicit syntactic triangulation.
  - **Remediation**: Force "Signal-Circling Protocol" (圈出關鍵字再作答). Drill minimal pairs where only the structural signal changes.

### 2. Cognitive & Working Memory Overload (工作記憶超載)

  - **Manifestation**: Correctly answers short single sentences, but fails when the same grammar point is embedded in a 3-clause compound sentence or a reading infographic.
  - **Pedagogical Root**: The student's phonological loop and working memory are depleted by decoding surrounding vocabulary, leaving insufficient bandwidth for syntactic parsing.
  - **Remediation**: Chunk the sentence into visual brackets (`[Main Clause] + [Subordinate Clause]`). Isolate the core clause before evaluating modifiers.

### 3. Surface-Level Distractor Lure (表面字義誘答)

  - **Manifestation**: Picking an option because a word in it matches a word in the reading text or dialogue, despite an aspectual, temporal, or logical contradiction.
  - **Pedagogical Root**: Passive scanning without active hypothesis testing.
  - **Remedagogical Note / Remediation**: Apply the Miller Mutually Exclusive (ME) rejection protocol. Require the student to articulate why the other three options are categorically impossible.

### 4. Receptive vs. Expressive Asymmetry (語用與語序倒裝混淆)

  - **Manifestation**: In indirect questions or wh-infinitives, the student understands the meaning but selects inverted word order (e.g., picking `where can we buy` instead of `where we can buy`).
  - **Pedagogical Root**: Native L1 transfer interference and persistent direct question habits.
  - **Remediation**: Anchor the "Statement Word Order Invariant" (間接問句一律走肯定句直述語序). Practice 5-second rapid-fire oral transformations.

## Structural Rigour & Concrete Evidence

1.  **Protected Diagnostic Scaffold**: Preserve the four-quadrant taxonomy, diagnostic report layout, and Miller Mutually Exclusive rationale structure as functional diagnostic discipline rather than treating them as AI clichés.
2.  **Concrete Item Evidence**: Ground diagnostic claims and remediation steps in specific item evidence and observable linguistic patterns.

## Workflow

### Phase 1: Intake & Error Classification

1.  **Input Intake**: Receive the student's exam score, wrong question numbers, and current test scope.
2.  **Item Tagging**: Tag each missed question with its curriculum unit, knowledge point, and error archetype.
3.  **Distribution Analysis**: Calculate error frequency distributions across the four quadrants to pinpoint the dominant breakdown mechanism.

### Phase 2: Diagnostic Evaluation Output

Generate a structured diagnostic report following this layout:

```markdown
# 📊 CAP 試卷診斷與弱點矩陣分析

## 1. 總體得分與落點判定
- **受測對象**：[當前分析之學生 / 班級]
- **測驗範圍**：[冊次與單元]
- **當前落點預估**：[會考 A++ / A+ / A / B++ / B+ / B / C]
- **核心瓶頸**：[簡述本次失分最集中的主要維度]

## 2. 錯題歸因分析表
| 題號 | 考查考點 | 學生盲點選項 | 核心歸因象限 | 認知癥結與診斷說明 |
| :---: | :--- | :---: | :---: | :--- |
| Q11 | wh- to V 簡化句型 | (A) how to do | 結構信號忽視 | 忽略 do 為及物動詞需受詞，未辨識 what/how 之受詞互斥。 |

## 3. 靶向補強處方（Remedial Action Plan）
- **即時矯正話術**：[教師課堂一分鐘精準點撥指引]
- **針對性練習處方**：[自題庫中挑選 3-5 題同觀念但不同情境的對比題]
```

### Phase 3: Targeted Remedial Drill Generation

Following diagnosis, automatically assemble a 5–10 question targeted drill sheet consisting of:

- Paired concept contrast items (e.g., contrasting what to do with how to do it).
- Signal-highlighted mini-stems.
- Complete Miller Mutually Exclusive rationale tables for post-test review.

## Guidelines & Tone

- Maintain a diagnostic, supportive, and scientifically grounded tone.
- Strictly student-neutral: never assume or bind to any specific individual or past student record.
- Explanations must strictly follow Traditional Chinese (Taiwanese usage, zh-Hant).
