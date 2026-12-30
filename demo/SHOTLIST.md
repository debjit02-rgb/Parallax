# Parallax | 78-second recording plan

Record the actual Studio and local judge replay at 1440 × 900. Hide credentials, account details and browser chrome. Keep “Recorded replay” visible throughout. Use saved runs only. The updated replay needs the local build. The public website still has the earlier demo.

## Shot list and voiceover

| Seconds | On screen | Narration |
|---|---|---|
| 0–7 | Show QR slider at 60 seconds. | At exactly sixty seconds this expired pass still works. Which change fixes it without breaking something else? |
| 7–16 | Fill Studio using the inputs below. Cut to saved history before starting any compute. Label this transition “Recorded run”. | Here’s a second bug from QuixBugs. Pin the repository revision, select one Python function and add three boundary checks. |
| 16–24 | Open Evidence in the saved run. Zoom into the example. | With minus eight, three and four, the best slice sums to seven. The original passes just four of nine checks. |
| 24–32 | Show saved Investigations and original AI hypotheses if retained. Otherwise show the two model attempts in the public replay. | Parallax tests competing AI proposals. A plausible explanation still needs to survive execution. Both first attempts failed every check. |
| 32–42 | Choose Three workers. Frame the recorded intervals and names. | A Fly connector fetched the source. Three Sprites ran isolated Python sandboxes. The run removed all six temporary directories. |
| 42–51 | Expand both rejected trials and point to their regressions. | These proposals broke four checks that used to pass. Expand each trial to see exactly what regressed. |
| 51–61 | Show the search retry and the running sum change. | A structural retry found the change. Drop a negative running sum to zero, so the next element can start a better slice. |
| 61–69 | Show clean verification and download the diff. | A fresh sandbox passed all nine checks. The patch passed another six hundred and twenty-five local cases. Download it for review. |
| 69–78 | Toggle Single controller and Three workers. Close on the distributed duration. | That distributed run took about one hundred and fifty seconds. Inspect the evidence yourself without a cloud account. |

## Studio inputs

Use [QuixBugs](https://github.com/jkoppel/QuixBugs) at `4257f44b0ff1181dedaedee6a447e133219fcebf`. Select `max_sublist_sum` in `python_programs/max_sublist_sum.py` and `json_testcases/max_sublist_sum.json`.

**Issue**  Maximum contiguous sum is wrong when the running sum becomes negative. Empty sublists allowed.

| Additional input | Expected |
|---|---|
| `[-8,3,4]` | 7 |
| `[-4,-2]` | 0 |
| `[3,-1,2]` | 4 |

## Evidence to keep visible

The distributed recording took 149.945 seconds. The serial recording used a different model. Avoid a speed comparison. The exported records preserve outcomes but omit the original hypothesis text. Use saved model text only if it still exists in private history. Credit the winning edit to structural search.
