# 재개 메모 (2026-12-14 PC 재시작으로 중단)

## 재개 결과 (2026-12-14 12:57 ~ 2026-12-16)
- 중단된 run 5개는 `$D/killed_20261214/`로 옮겼다. batch 2, 3은 끝났다(canneal lrt는 창 값으로 멈춤).
- 추가로 돌린 것: batch 4 `lt`(router 없는 묶음, 4앱), batch 5 `lr` 3앱 + L2M_10 GDVFS 4앱, batch 6 load만(`l`, streamcluster·dedup), batch 7 streamcluster L2M_10 GDVFS. `jobs_batch4.txt` ~ `jobs_batch7.txt`, `fill_any.sh`.
- HotSpot 후처리 A10d/A20d/R1 waffle stock 0.15(freqmine·swaptions) 5개를 다시 시작했다(freqmine R1은 이미 있음). 33 ms 창 transient가 매우 느려 2026-12-16 오전에도 진행 중이다(`$D/runs_hs_resume.out`, 끝나면 `runs.log`에 기록). 기준선이 수렴하지 않는 칸이라 README 표에는 쓰지 않으므로 결과를 기다리지 않았다. 끝난 뒤 `make_tables.py`를 다시 돌리면 `table_full.md`의 해당 칸이 채워진다.
- 결과와 판정은 README 7절에 있다. 아래는 재시작 당시의 메모다.

2026-12-14 약 13:00에 코디네이터가 PC1 WSL의 queue, gem5, bound_layout, hotspot을 종료했다. 이 파일은 그때까지의 상태와 이어 가는 방법이다. 경로 `$D` = `~/projects/swe3021-toolchain/p2check/layout_bound`, `$L` = 이 폴더(`/mnt/c/Users/user/orca/workspaces/swe3021-multicore-thermal/weakfish/research/core_hotspot/layout_bound`).

## 끝난 것 (다시 돌리지 않음)
- 7.1–7.2절 screening(`table_safe.md`), L2S_10/S0_00 전체 loop 192 run(`table_safe_full.md`), emu(`$D/emu/*_gdvfs_gen_L2S_10_*`), "all" 지연 묶음의 창 값(`$D/delay_all_window.json`, `delay.json`)
- gem5 GDVFS: `runs_L/bodytrack_L2S_10`, `runs_L/freqmine_L2S_10` (rc=0). team 쪽 swaptions·blackscholes·freqmine·bodytrack은 5절 run(`runs_L/<app>_team`)을 쓴다.
- 중간 결과: bodytrack L2S_10은 team 대비 +2.61% 빠름(회수 56%, 낮은 동작점 19.6 → 8.7%, 예측 8.6%).

## 중단된 run (출력 폴더가 남아 있어 run 스크립트가 "exists"로 멈춘다. 먼저 옮긴다)
| run | 상태 |
| --- | --- |
| `runs_L/blackscholes_L2S_10` | 6시간 4분, 미완 |
| `runs_L/swaptions_L2S_10` | 6시간 4분, 미완 |
| `runs_L/streamcluster_team` | 6시간 4분, 미완 |
| `runs_L/streamcluster_L2S_10` | 36분, 미완 |
| `runs_D/dedup_lrt` | 7분, 미완 |

```sh
D=~/projects/swe3021-toolchain/p2check/layout_bound; mkdir -p $D/killed_20261214
for r in runs_L/blackscholes_L2S_10 runs_L/swaptions_L2S_10 runs_L/streamcluster_team runs_L/streamcluster_L2S_10 runs_D/dedup_lrt; do
  mv $D/$r $D/killed_20261214/$(echo $r | tr / _); mv $D/$r.log $D/killed_20261214/$(echo $r | tr / _).log; done
```

## 남은 job (시작 전 `pgrep -c gem5.opt`로 다른 gem5가 없는지 확인, 팀원 run은 건드리지 않음)
- batch 2 나머지(6 run): `jobs_batch2_resume.txt`
  - `run_L2.sh` blackscholes / swaptions / streamcluster `L2S_10`, streamcluster `team`
  - `run_D.sh` dedup / streamcluster `lrt`
- batch 3(6 run): `jobs_batch3.txt`
  - `run_D.sh` swaptions / canneal / blackscholes / bodytrack / freqmine `lrt`, bodytrack `alus2`
  - canneal은 ROI가 4741 기록(약 95 interval)이라 매우 길다. 다른 run이 끝나면 멈추고 `post_D.py`의 고정 창 값으로 쓴다.

재개 명령:
```sh
L=/mnt/c/Users/user/orca/workspaces/swe3021-multicore-thermal/weakfish/research/core_hotspot/layout_bound; D=~/projects/swe3021-toolchain/p2check/layout_bound
bash $L/scripts/queue_any.sh $L/jobs_batch2_resume.txt queue_b2r.log 5
cd $D && setsid nohup bash -c "until grep -q DONE $D/queue_b2r.log; do sleep 120; done; [ \$(pgrep -c gem5.opt) -eq 0 ] && bash $L/scripts/queue_any.sh $L/jobs_batch3.txt queue_b3.log 5" > $D/chain_b3.out 2>&1 < /dev/null &
```
`queue_any.sh`는 각 줄을 `scripts/`에서 실행한다. run은 `$D/repoX`(지연 knob, 4e397f9)와 `$D/repoY`(split online, bc9648e) 사본을 쓰는데, 두 사본은 PC1 디스크에 그대로 있다.

## 후처리 (run이 끝난 뒤)
```sh
source ~/projects/swe3021-toolchain/venv/bin/activate
python3 $L/scripts/post_D.py $D $L      # table_delay.md, delay.json (lrt, alus2)
python3 $L/scripts/post_L2.py $D $L     # table_gem5_safe.md, gem5_safe.json (delay.json의 lrt를 순이득에 씀)
```
그다음 README 7절의 자리표시(FINAL_SUMMARY, DELAY_TABLE, CL_COST, CL_VERDICT, GEM5_TABLE, REVIEW, VERDICT)를 채운다. 7.3절 출처 설명은 "UCB 배선 scaling 정리"를 "배선 scaling 문헌(escholarship)"으로 고친다.
