# V3 interim receipt, December 5, 2026

The locked experiment tests 96 cases from 12 new synthetic families at block 17. The private free-GPU run was queued at this checkpoint. The CPU canary uses the same model revision, qualified adapter, FP32 and block 17 on one separate synthetic pair, scored under both A/B mappings and both patch directions. Its observations do not enter the locked test.

| Position | Matched donor | Route-only donor | Letter-only donor |
| --- | ---: | ---: | ---: |
| Changed flag | 0/4 | 0/4 | 0/4 |
| Delimiter | 0/4 | 0/4 | 0/4 |
| Final prompt token | 4/4 | 0/4 | 4/4 |

All four clean responses were correct and both forward-pass controls matched exactly. The table counts strict toward-donor flips. The canary has one synthetic pair and lacks the locked experiment's sham and random controls. It establishes that the intervention can flip those responses and gives the larger test an interpretation to check. It does not establish a routing mechanism or a persistent change to model weights.

[CPU canary margins](cpu-canary.json) · [Locked design](../../v3/LOCK.md)
