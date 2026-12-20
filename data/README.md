# Reading the public evidence

All times in the six-row example are relative. Dates use Korea Standard Time. No rows carry device addresses or motor values.

| File | Unit | Meaning |
|---|---|---|
| [runs.csv](runs.csv) | Day | Archive screening, eligible runs, planning cycles, distinct runs per event and release count |
| [events.csv](events.csv) | Anonymized physical execution | Candidate-selection counts and zero-based event indices for reproducing within-round counts |
| [proposal.json](proposal.json) | Two views from R52 | Saved structured answers. Pixel centers were read from the numbered overlays, relative to each image's top left. |
| [example.csv](example.csv) | Selected control observation | Recorded evidence with short editorial descriptions. Positive table offset means the stored image came later. |
| [observations.csv](observations.csv) | One gripper after closure | Visual reference, binary wrist score, measured wall time and anonymous source group. G identifiers are independent of R identifiers. |
| [wrist.csv](wrist.csv) | Hand | Reference counts using held as the positive class |
| [scoring.csv](scoring.csv) | Wrist test | Selection counts, operating point and timing across all queries |
| [profile.csv](profile.csv) | Trajectory split | Horizontal error on normalized strokes. Takes are split before fitting. |
| [landmarks.csv](landmarks.csv) | Shape panel | Seven-point returns and state labels. The two categories can overlap. |

In `events.csv`, `clip` identifies the excerpt in `media/` when one is available. `cycles` is the recording length in planning cycles. `right_first`, `left_first`, `invalid` and `other` partition the two-point proposal records. `point_id` and `no_marks` count follow-up point selection and no-candidate messages. Retries count separately.

The remaining fields are space-separated cycle indices. Empty cells mean no matching marker. `round` begins a new interval. `approach` and `close` describe the gripper approach and closure. `ok_left` and `ok_right` are approvals. `miss` records failed acquisition. `lift` marks completion of the lifting segment, `lay` and `back` the outward and return phases, and `release` a placement release request. Repeated commands within a phase can yield multiple indices. See [audit.py](../audit.py) for the exact rule and [the report](../docs/technical-report.md) for limitations.
