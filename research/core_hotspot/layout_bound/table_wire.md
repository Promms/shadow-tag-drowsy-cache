# 배선 지연 민감도 (1a 비용의 상한 쪽, gem5, GDVFS 없음)

cycles = ROI ticks / 333 (same markers = same work); change vs the HF base run (team binary behaviour, same options).
alu1 = IntAlu latency +1 cycle (bypass of a spread int ALU cluster), ld1 = load FU latency +1 (load-to-use of a spread lsu).

| 앱 | IntAlu +1: cycles % | load +1: cycles % |
| --- | --- | --- |
| swaptions | +3.31 | +0.33 |
| blackscholes | +2.99 | +1.30 |
| freqmine | +5.11 | +1.35 |
| bodytrack | +7.91 | +1.15 |
| 평균 (4앱) | +4.83 | +1.03 |
