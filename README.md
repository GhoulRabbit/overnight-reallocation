# What daily totals miss in overnight reverse repo

Zirun Nie · Qiuzhen College, Tsinghua University · 31 December 2026 · Version 2.0

[Paper](paper.pdf) · [Interactive data](https://ghoulrabbit.github.io/overnight-reallocation/) · [LaTeX](paper.tex) · [Replication guide](REPLICATION.md) · [Run record](REPRODUCED.txt) · [Cite](CITATION.cff)

## Information in transaction sizes and participation histories

On May 3, 2022, total take-up at the Federal Reserve’s overnight reverse repo facility fell by $50 million. Participants increasing their balances added $41.933 billion. The others withdrew $41.983 billion. We count the smaller of these two changes as the **offset**. A dollar can count again on a later transition. The records measure changes in balances and do not trace transfers.

With every daily amount visible but all names removed, how much information would a reader lose by replacing 748 participation lists with counts of continuous participation? One entry gives the number of labels active on **every** operation date of a specified window. The daily sizes already give the single-date counts.

Among tables that report all subwindows of a reported window, **exactly two minimal schedules recover both sharp bounds** on the observed panel. Each needs **2,744 counts**. They share 2,742. The choice is between May 5–10 and May 8–11, 2023, with one extra three-operation subwindow in either case. A fixed horizon needs 14,022 counts. If the schedule must work for all possible size lists on the same participation histories, it needs 234,212.

The paper gives different matching rules for the lower and upper endpoints. Each rule assigns the ends of continuous participation spells to their starts. The data exercise certifies sufficiency with integer prices and assignments. It certifies necessity with an adjacent-pair argument and 218 alternative panels. The dates are selected retrospectively and held fixed when comparing feasible histories.

[Schedules](results/schedules.csv) · [Counterexamples](results/deviations.csv) · [Uniform horizons](results/windows.csv) · [Two pivotal counts](results/critical.csv) · [Sensitivities](results/window_checks.csv)

## Daily releases and monthly snapshots

Across 66,397 settled positions from October 1, 2021 through September 30, 2024, cumulative offset was $22.957739 trillion. The following are separate disclosure experiments on the same data.

| Information available to the reader | Sharp minimum, $ billion |
|:---|---:|
| Daily totals with named opening and month-end balances | 0.000 |
| Also give the participant count each day | 2.613 |
| Replace the count with the daily participant list | 167.354 |
| Anonymous sizes each day, no named snapshots | 11,468.998 |
| Anonymous sizes and daily participation lists, no named snapshots | 11,697.216 |

With complete size lists, adjacent overlap counts alone recover 74.20% of the increase in the minimum attributable to participation lists. The shortest common horizon recovering the full-list minimum is 20 operations. For the maximum it is 16. Each cutoff depends on exactly one window given all shorter ones.

[Transition data](results/changes.csv) · [Monthly intervals](results/intervals.csv) · [Count restrictions](results/counts.csv) · [Active lists](results/network.csv) · [Snapshot designs](results/calendars.csv)

The sources are the New York Fed’s [transaction disclosures](https://www.newyorkfed.org/markets/omo_transaction_data), [operation results](https://markets.newyorkfed.org/static/docs/markets-api.html) and [archived terms](https://www.newyorkfed.org/markets/rrp_faq/rrp-faq-archive/rrp-faq-210922). The [manifest](data/sources.json) records all 24 raw URLs and digests.

## 隔夜逆回购总额掩盖了多少调仓

如果每天都公布各笔金额，去掉机构名称后，还需要补充多少信息才能确定抵消额的上下界？一条统计给出一段连续操作日中全程参与的机构数。规定披露一个窗口时也要披露它的全部子窗口，单日人数由金额列表直接读出。

在这 748 次操作中，统一统计到 20 次操作需要 14,022 条。允许每个起始日选用不同长度，恰好有两份最小清单，各需 2,744 条。两份清单共同保留 2,742 条，区别在 2023 年 5 月。固定同一批参与记录，若希望换成任何一组逐日金额都保留完整界限，最少需 234,212 条。

## Citation and contributions

Nie, Zirun (2026). *What daily totals miss in overnight reverse repo*. Research preprint, [version 2.0](https://github.com/GhoulRabbit/overnight-reallocation/tree/v2.0). The [first edition](https://github.com/GhoulRabbit/overnight-reallocation/tree/v1.0) was released on December 19, 2026.

I initiated this public-data finance project and chose to benchmark the results and keep closely related advances in one paper. Astra, an AI assistant from OpenAI, developed the question, arguments and proofs, reconciled the data, built and checked the replication package, and wrote and revised the manuscript. The first edition used GPT-6.3 Astra. Version 2.0 adds daily count restrictions, continuous participation, optimal schedules and their numerical certificates.
