# VLM-Guided Bimanual Garment Unfolding Without a Learned Action Expert

**Technical report · Physical AI Robot Learning · 20 December 2026**

[Project overview](../README.md) · [IEEE-format PDF](technical-report.pdf) · [LaTeX source](technical-report.tex) · [Offline viewer](../viewer.html)

## 1. Research question

Can a vision-language model select useful actions for a deformable object when touching it changes the scene? We studied the unfolding step of laundry handling on a physical dual-arm robot. A first grasp can move the target for the other hand, a closed jaw can miss the fabric, and a finished trajectory can leave the shirt folded over itself. Each creates a new visual question.

We found a physical sequence in which Qwen selected two cloth candidates, chose the right hand first and re-localized the free hand after contact. The robot spread the shirt and put it down. The logged sequence required no learned action expert. The task still required calibrated geometry, a state machine, hand-designed motion primitives and local motion checks. The result establishes feasibility for a manipulation sequence. It does not establish a complete laundry-folding procedure or a task success rate.

## 2. From an image to an action

The technical report situates this study alongside work on [dynamic cloth unfolding](https://proceedings.mlr.press/v164/ha22a.html), [numbered visual prompts](https://arxiv.org/abs/2310.11441), [spatial value maps](https://proceedings.mlr.press/v229/huang23b.html) and [relational keypoint constraints](https://proceedings.mlr.press/v270/huang25g.html). We did not perform a head-to-head benchmark against these systems.

| Decision | Input | Output and use |
|---|---|---|
| Where could the jaws engage? | Overhead RGB-D, cloth mask and local surface structure | The geometric front end numbers candidate points in the current crop. |
| What should happen first? | Numbered image and a constrained visual question | Qwen can propose a two-point spread, a single-point drag or completion. A two-point proposal names both marks and the leading hand. |
| Can the proposal be grounded? | Pixel candidates, measured depth, arm assignment and workspace geometry | Map candidates to local targets, favoring a nearby raised fold when the pixel remains on cloth. Check separation and arm ordering. |
| Did a hand actually acquire cloth? | Temporal wrist crops, overhead evidence and gripper state | Recheck after closure. Retain a verified hand while locating a new free-hand target. A miss can trigger another attempt. |
| What motion follows? | Approved targets and current task state | Generate geometric segments for approach, acquisition, lift, separation, return and release. Reobserve the table before choosing the next round. |

The reviewed execution branch requires Qwen. It starts a hold segment, then the scripted planner supplies the arm and jaw targets. The branch bypasses the diffusion action generator. Inverse kinematics and local checks remain downstream. The archive spans development revisions, so the code review describes the inspected branch. We cannot certify a byte-identical implementation for every archived run.

### Two independent answers from one attempt

| R52 · initial camera view | R52 · after the right grasp |
|---|---|
| ![Initial point candidates](../media/candidates.jpg) | ![Fresh points for the left hand](../media/relocalize.jpg) |
| `{"action":"fling","a":2,"b":4,"first":"right"}` | `{"mark":2}` for the left hand |

The saved response is drawn in red on each planner image. `fling` is the software label for the two-point branch. It makes no claim about ballistic flight. The planner assigns the two targets by horizontal order, separately from which hand moves first. Row 1 records the proposal, row 7 a right-hand approval, row 8 a request for fresh left-hand candidates and row 10 the new point selection.

The approximate centers of mark 2 are (327, 645) in the first 1024 × 948 image and (260, 631) in the later 1024 × 971 image. These are independently cropped views. Subtracting the pixel coordinates would not recover cloth displacement. A reference to a point must include its view. [Grounding replay](../grounding.py) demonstrates this distinction and rejects marks missing from the refreshed view.

### A data-informed motion prior

One return primitive has a fitted timing profile. This matters when interpreting the claim about an action expert. The profile captures how horizontal retraction leads vertical descent across demonstrations. It is shared across scenes. It receives no image and chooses no grasp.

Strokes were normalized to 33 samples, including both endpoints. Let `x` and `h` denote normalized horizontal and downward progress. For each take, compute the pointwise median of `x − h` over strokes, then take the pointwise median across training takes. A constrained fit adds a smooth, limited lead to the cubic baseline `p(t) = 3t² − 2t³`. The fitted curve is monotone, fixes the first and last two samples and limits first and second differences to the baseline peaks.

| Split by take | Takes | Strokes | Cubic horizontal MAE | Fitted horizontal MAE |
|---|---:|---:|---:|---:|
| Fit | 36 | 200 | 0.139592 | 0.131581 |
| Held out | 10 | 31 | 0.169057 | 0.159243 |

The mean absolute error averages normalized horizontal discrepancies across stroke samples. The relative reduction is 5.8% on held-out strokes. [These data](../data/profile.csv) measure agreement with a reference shape. They cannot establish that more garments were unfolded.

## 3. Evidence from physical runs

We screened 157 launch folders dated 16–17 December 2026 in Korea. Of those, 141 contained cycle logs and 65 contained a scripted action marker. Each of the 65 had a matching execution summary, a committed Qwen decision and at least one command recorded as sent and accepted. Acceptance is checked at run level. A single accepted command does not validate every later event.

| Recorded criterion | Dec 16 | Dec 17 | Total |
|---|---:|---:|---:|
| Eligible physical runs | 25 | 40 | 65 |
| Logged planning cycles | 1,154 | 4,099 | 5,253 |
| Runs with a close marker | 24 | 40 | 64 |
| At least one grasp approval | 17 | 35 | 52 |
| Approval for each hand in one round | 7 | 30 | 37 |
| At least one missed grasp | 19 | 23 | 42 |
| Lift complete | 5 | 21 | 26 |
| Outward placement | 5 | 19 | 24 |
| Return | 5 | 18 | 23 |
| Release request | 2 | 16 | 18 |
| Full event sequence in one round | 2 | 14 | 16 |

Except for the cycle row, each cell counts distinct runs. Categories overlap. One run can contain a miss, a retry and a release. There were 29 release markers across 18 runs. Day-to-day changes in task setup, controller versions and operator resets prevent a causal comparison between dates.

**Counting rule.** Split each run at its recorded round boundaries. Within a single round, require one approval per hand before a lift-complete marker. Both an outward marker and a return marker must occur from that lift marker up to, but excluding, a subsequent release request. No additional ordering between those two markers is imposed. Count each qualifying run once. This allows asynchronous approvals and cannot verify simultaneous retention.

**Timing of the two approvals.** Of 29 release requests, 26 in 16 runs satisfy this rule. For each qualifying release, select the latest qualifying lift. Take the final approval of each hand before that lift in the same round. The absolute difference between their planning row indices ranges from 9 to 77 with a median of 16. These are differences of logged indices. Elapsed time and camera age are separate quantities.

**Decisions before execution.** Across the 65 traces there are 118 recorded two-point proposals. The planner logged 30 right-first and 27 left-first proposals, rejected 59 as invalid and left two without either suffix. Depth, separation and side ordering are possible rejection points. The aggregate flag does not identify which test failed. Free-hand searches separately returned 50 numbered selections and 57 no-candidate markers, including retries. These are event counts. A single run can contribute several.

[Anonymized cycle indices](../data/events.csv) · [Screening counts](../data/runs.csv) · [Counting code](../audit.py)

### Three selected excerpts

| Case | Before | During | After |
|---|---|---|---|
| [R52 · right first](../media/spread.mp4) | ![Bunched shirt](../media/spread-00.jpg) | ![Fabric spans both hands](../media/spread-20.jpg) | ![Wider strip with folds](../media/spread-32.jpg) |
| [R37 · left first](../media/reverse.mp4) | ![Left grasp](../media/reverse-10.jpg) | ![Second example of spreading](../media/reverse-26.jpg) | ![Second placement](../media/reverse-39.jpg) |
| [R58 · loss of contact](../media/loss.mp4) | ![Controller approves left grasp](../media/loss-76.jpg) | ![Left jaw looks empty](../media/loss-78.jpg) | ![Table view after release](../media/loss-85.jpg) |

All three excerpts come from 17 December. The silent table crops cover about 72.5 seconds at 8×, 75.7 seconds at 8× and 17.2 seconds at 4× respectively. The clips sample the nearest available camera frames on a regular time grid. Playback can repeat a frame. We reviewed sampled views around the 29 releases and selected contrasting examples. This was a qualitative review without frame-by-frame success labels across the cohort.

R58 demonstrates the limit of event scoring. In the second round the controller approved the right and left grasps at rows 59 and 76, recorded a completed lift at 78 and requested release at 81. At row 78 the cloth is concentrated on the right and the left gripper appears empty. That round satisfies the event rule. We cannot infer continued contact from that rule alone.

## 4. Wrist evidence and shape estimation

**Wrist question.** Does the newest frame show fabric captured by this gripper? The offline test uses a 288 × 888 JPEG containing three chronological fingertip crops, oldest at the top. This isolates a visual question from the live controller's fused grasp decisions.

We selected closure episodes from 16 December. Each required a preceding open state, a sustained closed observation and a nearby table frame within 250 ms. The sampler preferred the second eligible observation within a closure, fell back to the first, and spread selections across recordings before taking repeats. The 96 inputs include 48 per hand from 50 runs. Twenty-four source runs overlap the physical cohort. Clear labels span 39 runs. Several observations can come from the same run.

The saved test used Qwen4-35B-A3B, UD-IQ2_S quantization, an F16 vision projector and llama.cpp on one RTX 4090. The binary score is `exp(log P(A)) / (exp(log P(A)) + exp(log P(B)))`, where A means held and B means empty. The test calls a score of at least 0.40 held. This relative score is not a calibrated probability of mechanical retention.

| Hand | Inputs | Uncertain | True held | True empty | False held | Missed held | Correct / scored |
|---|---:|---:|---:|---:|---:|---:|---:|
| Left | 48 | 19 | 11 | 17 | 0 | 1 | 28/29 |
| Right | 48 | 16 | 14 | 17 | 0 | 1 | 31/32 |
| Combined | 96 | 35 | 25 | 34 | 0 | 2 | 59/61 |

Visual reference coverage was **61/96 (63.5%)**. Accuracy on that subset was **96.7%**, with 25/27 held cases recovered and 0/34 empty cases called held. Excluding ambiguous observations can materially inflate apparent performance. Zero observed false positives on a small subset provides limited evidence about the next grasp. These labels reflect visible contact, with no independent force measurement.

After three warm-up requests, median wall time across all 96 queries was **160.95 ms** and the 95th percentile was **165.99 ms**. The timer covers request construction from in-memory JPEG bytes, a local server call and score extraction. Camera capture, transport between machines, multistep planning and physical motion lie outside the timer.

[Scores and labels](../data/observations.csv) · [Confusion counts](../data/wrist.csv) · [Test setup](../data/scoring.csv)

**Shape question.** Did the shirt become flat? A separate retrospective check looked for the neckline, two shoulders, two sleeve ends and two hem corners in 22 views from nine recordings. Only three views returned seven points. The check marked 13 views unassessable and nine uncertain. It made no definitive flatness decisions on this panel. A low height or a larger silhouette alone can hide a folded sleeve. [Landmark counts](../data/landmarks.csv)

## 5. Reconstructing one decision

![Offline decision review with two wrist views and an overhead view](../media/replay.png)

The [viewer](../viewer.html) reconstructs six points in R52. Qwen decisions are joined by their source camera timestamps, with unique handoffs and matching commit records. The saved left and right labels agree with the control log at the six selected rows. The wrist crops come from the corresponding logged control cycles. Table frames are the nearest stored observations. The Qwen evidence predates those control observations.

| Row | Elapsed (s) | Recorded event | Left score | Right score | Evidence age (s) |
|---:|---:|---|---:|---:|---:|
| 0 | 0.000 | Survey | 0.100 | 0.133 | 1.808 |
| 7 | 16.553 | Right grasp accepted | 0.000 | 0.637 | 1.336 |
| 16 | 36.476 | Left grasp accepted | 0.612 | 0.624 | 1.684 |
| 20 | 46.122 | Lift complete | 0.527 | 0.551 | 1.650 |
| 29 | 67.281 | Release requested | 0.627 | 0.669 | 1.608 |
| 32 | 72.486 | Next round requested | 0.000 | 0.000 | 1.014 |

The nearest overhead frame differs from the cycle observation by up to 132 ms. The age column measures the difference between the observation clock and the source capture for the decision. This includes asynchronous reuse and differs from single-query inference time. The current images cannot be assumed to be the exact inputs that generated the displayed scores.

**What the release reproduces.** [The trace](../data/example.csv) includes recorded labels and scores plus an editorial context field. The reference replay combines these fields into symbolic actions. It has no model, camera or actuator connection. At row 20 a reviewer can interrupt the proposed return. At a one-second evidence limit, all six rows request a fresh observation. These are counterfactual checks. Neither action rewrites the archived events. The public data support recalculating the summaries and replaying selected decisions. Repeating live inference or reproducing all physical runs would require the original inputs, calibration and control stack.

## 6. From cloth to a greenhouse experiment

**Proposed question.** Can an operator and a VLM keep track of the same partially hidden fruit when a nearby leaf moves? The garment experiments motivate the question because the initial intervention changes both visibility and reachability. Plants add attachments, damage risk and distractors that a loose shirt does not model. We have no crop or greenhouse outcomes in this study.

| Study component | Proposed implementation | Measurement |
|---|---|---|
| Visual question answering | Ask which fruit cluster is visible and which leaf obscures it. Permit an explicit unknown answer. | Correct part and occluder among visible cases, plus coverage |
| Editable 3D scene | Associate calibrated multi-view depth with persistent part IDs. Let the operator split or merge a leaf and revise an anchor. | Identity switches and 3D localization error on visible landmarks |
| Temporal representation | Add timestamps, observation confidence and occlusion state. Evaluate a dynamic neural representation against stored depth snapshots. | Reidentification after occlusion and uncertainty under missing evidence |
| Predictive modeling | Predict which previously hidden area a candidate viewpoint would expose. Compare against the next acquired view. | Predicted and observed visibility gain, with calibration error |
| Human intervention | Let an operator approve, edit, defer or veto an inspection target. Invalidate the old proposal after a scene change. | Wrong-target proposals, corrections, review time and abstentions |

Begin with recorded views and human-annotated part identity. Compare carrying a point forward, re-grounding on each image, and re-grounding with persistent 3D identity. Use the same occlusions across conditions, split by plant and keep ambiguous cases in the coverage denominator. A first robot study would be limited to operator-reviewed viewing positions. Physical crop manipulation and editable 4D neural reconstruction remain future work.
