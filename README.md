# VLM-Guided Bimanual Garment Unfolding Without a Learned Action Expert

**From vision to action with Qwen** · [IEEE-format report (PDF)](docs/technical-report.pdf) · [LaTeX](docs/technical-report.tex) · [Methods and evidence](docs/technical-report.md) · [Replay instructions](#replay-the-decisions)

Can a vision-language model guide two robot arms through a task where **the first grasp changes the second target**? We tested this on a real shirt. Qwen selected numbered points and a leading hand, then chose a new target after the cloth moved. A geometric planner turned those decisions into motion without calling a trained action policy.

<p align="center">
  <a href="media/spread.mp4"><img src="media/spread.gif" width="510" alt="Two grippers acquire opposite sides of a bunched blue shirt, separate and lay the fabric back on the table"></a>
</p>

**One physical unfolding attempt at 8× speed.** The right gripper takes hold first. The left joins, the arms spread the fabric, and the shirt comes back to the table. Folds remain. The controller asks for another round. This is the unfolding step in a laundry workflow. A complete folded garment remains an open goal.

## Watch the target change

| Initial proposal | After the right grasp |
|---|---|
| ![Five numbered cloth candidates on the bunched shirt](media/candidates.jpg) | ![The right gripper has moved the cloth. Three new candidates are visible](media/relocalize.jpg) |
| Qwen selects **2 and 4**, right hand first. | Qwen selects **2** for the free left hand on a **new** image. |

These are saved planner views with the model responses overlaid. The same number identifies different pixels in each crop. The system uses RGB-D geometry to ground the selected point, checks for cloth in the jaws using wrist views, then decides whether to retry or continue. A state machine, geometric motion primitives and inverse kinematics handle execution. The VLM supplies the visual decisions. It never has to predict joint commands.

The planner logged **118 two-point proposals**. It marked 59 as invalid, recorded a leading hand for 57 and left two without either label. A plausible image point can still fail a geometry check.

[Inspect the recorded answers](data/proposal.json) · [Replay the grounding step](grounding.py)

## What happened on the robot?

| Silent clip | What to look for |
|---|---|
| [Right hand leads · 8×](media/spread.mp4) | The second target changes after the first lift. Both sides of the shirt move apart. |
| [Left hand leads · 8×](media/reverse.mp4) | A different grasp order leads into another placement attempt. |
| [Loss of contact · 4×](media/loss.mp4) | The left gripper appears empty as the arms separate. The controller still records a completed lift. |

Across **65 physical runs** on 16–17 December 2026, 37 contained a grasp approval for each hand within one round. Across 16 runs, 26 release requests followed both approvals, a lift and outward and return motion markers in the same round. The two approvals were a median of **16 planning rows apart**. These counts describe controller events. The loss-of-contact example shows why video review is essential before counting physical successes.

A separate wrist-image test classified **59 of 61 visually decidable observations** correctly. The other 35 of 96 observations were visually ambiguous. The [report](docs/technical-report.md#4-wrist-evidence-and-shape-estimation) separates grasp evidence, action execution and garment state.

[![Reconstructed review screen with a table view, left and right wrist crops, scores and the timing of the observation](media/replay.png)](viewer.html)

*Offline reconstruction from real frames and recorded decisions. The scores came from an earlier camera exposure. The review checkbox is a demonstration of a human intervention.*

## Replay the decisions

Clone or download the repository and open `viewer.html` locally. Use the arrow keys to step through six moments. Select **Pause this example for a human check** to see how an operator can interrupt the proposed next step while the historical record stays intact.

For a reproducible offline check, use Python 3.10+ with the standard library.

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

`grounding.py` interprets the two saved answers in image space. `audit.py` checks the summaries against 65 event traces and 96 wrist observations. `replay.py` recomputes the published counts and proposes discrete actions from logged labels and annotated context. Shortening the example age limit to one second makes all six observations request a fresh view. All scripts work offline. Live inference, robot drivers, raw sessions and model weights are outside this release.

## Build the technical report

The independent report uses the IEEEtran conference template. To rebuild it with [Tectonic](https://tectonic-typesetting.github.io/), run `cd docs && tectonic technical-report.tex` from the repository root. With a full TeX Live installation, run XeLaTeX twice from `docs/`. The figures use the published images in `media/`.

## Why this matters for greenhouse robotics

Moving a leaf to inspect a fruit can change which point is visible and which part a robot could safely approach. The analogous question here is *which part of the shirt can the other hand reach after the first hand moves it?* In both cases, an operator benefits from seeing the proposed target, its supporting view and the age of that view.

The [proposed greenhouse experiment](docs/technical-report.md#6-from-cloth-to-a-greenhouse-experiment) would test persistent plant-part identity, editable 3D observations and an operator's ability to correct a target. The physical evidence in this repository comes entirely from garment manipulation.
