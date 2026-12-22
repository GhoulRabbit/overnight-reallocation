# What daily totals miss in overnight reverse repo

Zirun Nie · Qiuzhen College, Tsinghua University · 19 December 2026 · Version 1.0

[Paper](paper.pdf) · [Explore 747 transitions](https://ghoulrabbit.github.io/overnight-reallocation/) · [LaTeX source](paper.tex) · [Replication](REPLICATION.md) · [Run record](REPRODUCED.txt) · [Cite](CITATION.cff)

## Changes in overnight reverse repo positions at stable aggregate volumes

How much can overnight reverse repo positions change on a day when total take-up barely moves?

On May 3, 2022 the Federal Reserve's ON RRP facility shrank by $50 million. Rising positions gained $41.933 billion while others fell by $41.983 billion. The **offset** counts the smaller of the two sums once, on each consecutive pair of operations.

The 748 regular operations from October 2021 through September 2024 had a cumulative offset of $22.958 trillion. In counterfactual releases drawn from the same historical data, the sharp lower bound is

* **zero** with daily totals and full named amounts at the opening and every month-end,
* **0.73%** of the observed offset after adding every day's participant list, and
* **49.96%** if instead the observer sees just the size of each position every day with all identities removed and no named snapshots.

These are cumulative changes in balances. A dollar can contribute on multiple dates. The calculations do not trace transfers between institutions.

## Dates with the most informative disclosures

For daily totals and two named endpoints, the minimum equals the positive part of required increases at the endpoints less the sum of positive aggregate changes. Every integer profile of that minimal mass is feasible. With a budget for extra snapshots, the largest guaranteed expected share reduces exactly to the worst coverage probability of adjacent interior pairs. We give a near-optimal cyclic calendar, an exact flow formulation and a retrospective comparison.

[Transition data](results/changes.csv) · [Block bounds](results/intervals.csv) · [Daily list certificates](results/network.csv) · [Calendar scores](results/calendars.csv) · [Summary](results/summary.json)

Sources include the New York Fed's [historical transaction disclosures](https://www.newyorkfed.org/markets/omo_transaction_data), [operation results](https://markets.newyorkfed.org/static/docs/markets-api.html) and [archived terms](https://www.newyorkfed.org/markets/rrp_faq/rrp-faq-archive/rrp-faq-210922). The [manifest](data/sources.json) records every raw URL and digest.

## 隔夜逆回购总额与个别头寸变动

隔夜逆回购总额掩盖了多少调仓？

纽约联储每天公布总额。要判断多少增持与减持相互抵消，知道每天有哪些交易对手更有用，还是知道每天各笔金额更有用？这批历史数据中，每天的参与名单配上月末完整持仓，也只锁定实际抵消额的 0.73%。每天只公布匿名金额，反而能锁定 49.96%。论文还给出固定披露天数下的最优保证，说明为什么相邻两天的记录特别有用。

## Citation and contributions

Nie, Zirun (2026). *What daily totals miss in overnight reverse repo*. Research preprint, version 1.0. [Fixed release](https://github.com/GhoulRabbit/overnight-reallocation/tree/v1.0).

I initiated the public-data finance research program. Astra, an AI assistant from OpenAI, formulated this question, developed the proofs, carried out the empirical research, wrote and ran the programs and drafted and revised the paper. The model was GPT-6.3 Astra.
