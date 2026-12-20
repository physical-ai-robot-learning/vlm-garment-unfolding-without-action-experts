# VLM-Guided Bimanual Garment Unfolding Without a Learned Action Expert

[Technical report (PDF)](docs/technical-report.pdf) · [LaTeX](docs/technical-report.tex) · [Methods and evidence](docs/technical-report.md) · [Replay the decisions](#replay-the-decisions)

**Where should the second gripper go after the first one moves the shirt?** I used Qwen to choose the grasp order and update the second target from a fresh image. A geometric planner used measured depth to turn each choice into motion on two reBot arms.

It took me **about a month** to progress from [grasping a single sleeve](https://github.com/physical-ai-robot-learning/egocentric-garment-manipulation/blob/main/docs/history.md#pinching-10-30--11-02-first-real-robot-grasps-trials-not-counted) to spreading a shirt with both hands using a diffusion policy trained on egocentric HandUMI demonstrations. Reusing the calibrated robot and cameras, I extended the sequence in **one additional day of development**. With Qwen selecting targets and geometry guiding the arms, the robot revised its second grasp, spread the shirt, laid it back down and requested another round.

| [HandUMI + DiT · 4 Dec · 4×](https://github.com/physical-ai-robot-learning/egocentric-garment-manipulation/blob/main/media/bimanual_spread_20261204_175332.mp4) | [Qwen + geometry · R52 · 17 Dec · 8×](media/spread.mp4) |
|---|---|
| [![Both grippers hold the fabric as their separation increases](https://raw.githubusercontent.com/physical-ai-robot-learning/egocentric-garment-manipulation/main/media/bimanual_spread_20261204_175332.gif)](https://github.com/physical-ai-robot-learning/egocentric-garment-manipulation/blob/main/media/bimanual_spread_20261204_175332.mp4) | [![The right gripper lifts a fold, the left gripper joins, and the arms spread the shirt and return it to the table](media/spread.gif)](media/spread.mp4) |
| The clip begins with both jaws holding cloth. Their separation grows from [269 to 435 mm](https://github.com/physical-ai-robot-learning/egocentric-garment-manipulation/blob/main/media/README.md#bimanual-spread-on-4-december-2026). | Watch the loose side shift after the right grasp. The left hand reaches for the updated target. Folds remain after placement. |

These are my development milestones on a shared platform. The clips show different stages at different playback speeds. The [Qwen evaluation archive](data/runs.csv) spans 16–17 December 2026.

## What changes when the shirt moves?

In my [earlier regrasp study](https://github.com/physical-ai-robot-learning/egocentric-garment-manipulation/blob/main/report/evidence/contact/README.md#4-recovering-examples-for-the-underrepresented-direction), I screened 49 candidate regrasp sequences. I reconstructed the trajectories of both grippers and checked them with inverse kinematics. Only 17 sequences provided all 32 action steps. Masking unusable steps let me keep 12 more as partial sequences.

**In R52, the robot reused the same approach, closure and lift routines.** When Qwen selected a new mark, the planner recomputed the 3D target and the path to it. This adjustment took place during the attempt without another demonstration or a training run.

This design shifts effort toward camera calibration and geometric checks. Its recurring cost includes a visual query each time the robot needs a new target. The [proposed comparison](docs/technical-report.md#6-the-cost-of-adapting-a-grasp) tracks operator hours, energy per verified spread and grasp accuracy on matched layouts.

## Watch the target change

| R52 · Before contact | R52 · After the right grasp |
|---|---|
| ![Five numbered grasp candidates in the initial overhead view](media/candidates.jpg) | ![Three newly numbered candidates for the left gripper after the cloth moved](media/relocalize.jpg) |
| Qwen chooses **2 and 4**, right hand first. | Qwen chooses **2** for the free left hand. |
| `{"action":"fling","a":2,"b":4,"first":"right"}` | `{"mark":2}` |

**Mark 2** appears in both answers. In the first crop it marks a point near (327, 645). In the second it marks a point near (260, 631). Each crop has its own coordinate system and candidate list. The robot must look up the mark in the view that produced it. Subtracting those coordinates would give a misleading estimate of cloth motion.

[Saved model answers](data/proposal.json) · [Image-space replay](grounding.py) · [Six observations from R52](data/example.csv)

### From a visual decision to arm motion

1. **Propose.** The planner finds folds in an overhead RGB-D image and numbers candidate points on the cloth. Qwen can select a two-point spread, a one-point drag or completion. The saved label `fling` selects the two-point branch.
2. **Ground the choice.** Measured depth locates each target in 3D. The planner can refine it to a nearby raised fold inside the cloth mask. It checks separation and assigns the image-left and image-right points to their respective arms. Qwen chooses which arm goes first.
3. **Check contact and look again.** After closure, the controller combines wrist views, overhead evidence and gripper state. A missed grasp can trigger a retry. An approved first grasp can prompt a fresh search for the free hand.
4. **Execute.** A state machine sequences approach, lift, separation, return and release. Geometric motion primitives and inverse kinematics generate the targets. The inspected branch bypasses the diffusion action policy.

Across 118 two-point proposals, the planner marked 59 invalid, logged 30 right-first and 27 left-first decisions, and left two unclassified. The logs do not identify which individual geometry check rejected each proposal.

### Checking the return motion

The robot reuses one [timing curve](docs/technical-report.md#a-data-informed-motion-prior) to coordinate horizontal retraction and vertical descent. I fitted it on 200 strokes from 36 recordings. On 31 strokes from 10 held-out recordings, normalized horizontal mean absolute error fell from **0.1691 to 0.1592** relative to a cubic timing curve. That **5.8%** reduction measures agreement with the demonstrated return trajectory. Jaw position error at contact remains an open measurement. [Recorded errors](data/profile.csv)

## What happened on the robot?

| [R37 · Left hand first · 8×](media/reverse.mp4) | [R58 · Apparent loss of contact · 4×](media/loss.mp4) |
|---|---|
| [![The left gripper takes hold first, the right joins and the shirt spans both hands during the spread](media/reverse.gif)](media/reverse.mp4) | [![The grippers separate, leaving the left jaw apparently empty while the shirt follows the right gripper](media/loss.gif)](media/loss.mp4) |
| The left gripper holds the first fold while the right approaches. Fabric spans both hands during the lift. | The controller approves both grasps. As the arms separate, the cloth follows the right gripper and the left jaw appears empty. |

R37 and R58 were recorded on 17 December 2026. Select any animation to open its MP4.

## How long can a grasp approval be trusted?

In the second round of R58, the controller approved the right grasp at planning row 59 and the left at row 76. It logged lift completion at row 78 and requested release at row 81. The [image at row 78](media/loss-78.jpg) shows why it is worth checking both jaws again during the lift.

| Recorded event on 16–17 December 2026 | Distinct physical runs |
|---|---:|
| Qwen decision and at least one accepted robot command | 65 |
| At least one grasp approval | 52 |
| Both hands approved in the same round | 37 |
| Both approvals, a completed lift, outward and return motion markers, then a release request in one round | 16 |

Across 5,253 planning cycles, **26 of 29 release requests** met the last criterion. They came from 16 runs because a run can contain several rounds. The two approvals were a median of **16 planning rows apart** (range 9–77). Row counts measure separation in the log. Physical contact can change in the interval, so these counts cannot establish a task success rate.

[Run selection](data/runs.csv) · [Event indices](data/events.csv) · [Counting rules](audit.py)

### What the wrist camera can verify

In a separate offline test, Qwen saw three successive wrist crops and judged whether the latest one showed fabric held in the jaw. At the recorded threshold of 0.40, its answers agreed with **59 of 61** clear visual labels. Only **61 of 96** observations (63.5%) had a clear visual reference.

| Visual reference | Qwen predicted held | Qwen predicted empty |
|---|---:|---:|
| Held | 25 | 2 |
| Empty | 0 | 34 |
| Uncertain | 13 | 22 |

Of the 38 observations classified as held, 13 had an uncertain visual reference. Their true contact state remains unresolved. A useful next experiment would compare acting on the last approval with requesting a fresh wrist view before separation. A reviewer could flag ambiguous cases and measure how often the new view changes the action.

[Wrist observations](data/observations.csv) · [Scoring setup](data/scoring.csv) · [Selection and limitations](docs/technical-report.md#4-wrist-evidence-and-shape-estimation)

## Replay the decisions

[![Offline viewer for the overhead image, both wrist crops, grasp scores and age of the evidence](media/replay.png)](viewer.html)

Open `viewer.html` locally and use the arrow keys to inspect six moments in R52. **Pause at lift completion.** The wrist scores shown there come from a capture 1.650 seconds earlier than the displayed control observation. Select **Pause this example for a human check** to interrupt the proposed next step in the replay. The recorded action stays visible.

The replay also lets you change the second target or require fresher evidence. Run these examples with Python 3.10+ and the standard library.

```sh
git clone https://github.com/physical-ai-robot-learning/vlm-garment-unfolding-without-action-experts.git
cd vlm-garment-unfolding-without-action-experts
python3 grounding.py
python3 grounding.py --review-mark 3
python3 audit.py
python3 replay.py
python3 replay.py --max-age 1
python3 replay.py --review-at 20
python3 -m unittest discover -s tests
```

| Offline check | Expected behavior |
|---|---|
| [Grounding](grounding.py) with `--review-mark 3` | Replace the second selection in the refreshed view and flag the edit for review. |
| [Replay](replay.py) with `--max-age 1` | Request a fresh observation at all six moments. The evidence is 1.014–1.808 seconds old. |
| Replay with `--review-at 20` | Pause the proposed return at the lift-complete row. |
| [Audit](audit.py) | Rebuild the run counts, approval gaps and wrist confusion counts from the [public records](data/README.md). |

These checks use saved model responses, logged labels and annotated context. The public release excludes live inference, model weights, raw sessions and robot drivers. The review controls affect only the offline replay.

## Build the technical report

The report uses the IEEEtran conference template. Run `cd docs && tectonic technical-report.tex` with [Tectonic](https://tectonic-typesetting.github.io/), or run XeLaTeX twice from `docs/` with a full TeX Live installation. The figures use the published images in `media/`.
