# ReceiptChef - Ingredient-Photo Recognition Clarification Questions

**Stage**: INCEPTION - Change Request, clarification round 1
**Source**: answers in `photo-recognition-change-questions.md` (Q1 A, Q2 A, Q3 A, Q4 A, Q5 A, Q6 A, Q7 A, Q8 A, Q9 A, Q10 C, Q11 A, Q12 A, Q13 B, Q14 A, Q15 B, Q16 A, Q17 A, Q18 A, Q19 A)
**Created**: 2026-12-05

Fifteen of the 19 answers are clear and consistent. Two answers are missing their details, and two pairs of answers need clarifying before the artifacts can be updated. Please answer by filling in the letter after each `[Answer]:` tag, and add any text where asked.

---

## Gap 1: Question 10 (photo test fixtures)
You answered **C) Other**, but no description was added after the tag.

### Clarification Question 1
Which photo test fixtures should we collect?

A) Use original option A after all: 6-10 photos (at least 2 fridge, 2 pantry, 2 counter; at least one with non-English packaging and one with look-alike produce), each with an expected-ingredients JSON

B) Use original option B after all: 3-5 photos, mainly fridge shelves

C) Other (please describe the fixture set you want after [Answer]: tag below: number of photos, kinds of photos, and who collects them)

[Answer]: C — 6 photos: 2 fridge shelves, 2 pantry shelves, 2 counter layouts; at least one with non-English packaging and one with look-alike produce (e.g., bok choy / choy sum); each with an expected-ingredients JSON; no people or personal items in frame. [Name who collects them, e.g. "each member takes 1–2 in their own kitchen."] With 11 days left, 6 covers every case we need to test.

---

> **Still needed (2026-12-05)**: the answer still contains the placeholder "[Name who collects them, e.g. ...]". Please write who collects the 6 photos (for example, "each member takes 1-2 in their own kitchen", or names per photo type) on the line below. This is only needed for the Units of Work revision (prerequisites table).
>
> Who collects the photo fixtures:

---

## Gap 2: Question 19 (unit owners)
You answered **A) Yes, owners are listed below**, but no names were added after the tag.

### Clarification Question 2
Please record the owners agreed by the team.

A) Owners are listed after the [Answer]: tag below, one line per unit (U1 Foundation, U2 Ingredient Intake, U3 Recipe Engine, U4 Follow-Up, U5 Planner)

B) Owners have not been agreed yet: keep them blank and record them before Construction starts

C) Other (please describe after [Answer]: tag below)

[Answer]: A

> **Still needed (2026-12-05)**: option A was chosen again, but no names were added. Please add one line per unit below before the Units of Work revision. Requirements, stories, and design can be revised without them.
>
> U1 Foundation:Shuyi
> U2 Ingredient Intake:Rita
> U3 Recipe Engine:uki
> U4 Follow-Up:quintus
> U5 Planner:zhigu

---

## Ambiguity 1: Photo persona vs. demo journey (Q14 A vs. Q15 B)
Q14 A gives the photo stories to **P2 Omar**, who buys at a market with no itemized receipt and photographs his fridge. Q15 B adds the fridge photo to **Journey A**, which uses **P1 Mei** (Journey C continues from Journey A). So the demo would show Mei using a photo, and Omar's no-receipt case would not appear in any journey.

### Clarification Question 3
How should the persona and journey fit together?

A) Keep both answers: Omar carries the photo stories; Journey A (Mei) uses one receipt plus one fridge photo. Mei's persona is updated to say she also photographs groceries she already has at home. Omar's no-receipt case is covered by stories only, not by a demo journey

B) Keep Journey A as the receipt-plus-photo demo, but have Mei carry the photo stories as well (Q14 changes to B); Omar stays as in the approved personas

C) Keep Q14 A, and change Journey B (Omar, peanut allergy) to start from one fridge photo instead of receipts; Journey A stays receipt-only (Q15 changes from B)

D) Other (please describe after [Answer]: tag below)

[Answer]: C — Omar is the user with no itemized receipt, so his Journey B should start from a fridge photo. The demo then shows photo recognition and the peanut-allergy check on photo items in one flow, and Journey A stays receipt-only and stable.

---

## Ambiguity 2: Photo priority (Q18 A vs. updated vision.md and README.md)
Q18 A makes the photo parts of U2 the **first thing to cut** if time runs short. The updated `vision.md` and `README.md` list ingredient photos as MVP scope, and the feature came from TA feedback. `requirements.md` marks every requirement Must unless stated otherwise (MoSCoW), so this needs an explicit priority.

### Clarification Question 4
What priority should the ingredient-photo requirements have?

A) **Should**: built in U2 right after the receipt flow works, and cut first if time runs short. If it is cut, the team tells the TA and updates `vision.md` and `README.md`

B) **Must**: built in U2 right after the receipt flow works. If time runs short, other work is cut first (Q18 changes from A to B)

C) Other (please describe after [Answer]: tag below)

[Answer]: A — Should: receipts are the core flow, so the photo work is cut first if time runs short. If it is cut, we tell the TA and update vision.md and README.md.
