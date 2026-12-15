# 지연 민감도 (gem5, GDVFS 없음, HF base 대비)

Finished runs (rc=0): ROI cycles (ticks / 333, same markers = same work) vs the HF base run.
Unfinished runs (stopped early, e.g. canneal): fixed-cycle window = the first N complete 100k-cycle records of both runs;
slowdown = base instructions / run instructions - 1 over that window (commitStats0.numInsts, 16 cores). This mixes in
thread-phase noise (c6_gating 4) and is marked as a window value.
all = load/store FU latency +1 (lsu, mmu TLB, L2 strip on the load path), iewToCommitDelay +1 (ROB), issueToExecuteDelay
+1 (RF read), Garnet router latency 2 (router). alus2 = 2 of 4 int ALUs +1 cycle (two-cluster bypass estimate, CL).

| run | 종류 | 시간 증가 % |
| --- | --- | --- |
| blackscholes_all | window 544 records | +25.60 |
| blackscholes_lrt | full | +3.39 |
| blackscholes_lt | full | +3.36 |
| bodytrack_alus2 | full | +7.91 |
| bodytrack_lr | full | +2.64 |
| bodytrack_lrt | full | +2.86 |
| bodytrack_lt | full | +2.25 |
| canneal_all | window 917 records | -30.65 |
| canneal_lrt | window 1466 records | -18.96 |
| dedup_all | window 808 records | +15.82 |
| dedup_l | window 1257 records | +4.85 |
| dedup_lrt | full | +2.88 |
| dedup_lt | full | +1.16 |
| freqmine_lr | full | +1.70 |
| freqmine_lrt | full | +2.80 |
| streamcluster_all | window 427 records | +27.57 |
| streamcluster_l | window 652 records | +0.62 |
| streamcluster_lrt | full | +9.94 |
| streamcluster_lt | full | +2.25 |
| swaptions_all | window 440 records | +13.52 |
| swaptions_lr | full | +0.52 |
| swaptions_lrt | full | +0.76 |
