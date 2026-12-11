# Where do helpdesk tickets get stuck?

**A process-mining analysis of 4,580 IT support tickets with Python and pm4py.**

Using only the event log of a real helpdesk (an Italian software company), this project
reconstructs how support tickets actually flow, checks how standardised the process is,
and finds where — and why — time is lost.

![Performance map of the ticket process](figures/07_performance_dfg_top10.png)
<sub>Process map of the 10 most common paths (87.7% of tickets). Labels show the median time between steps.</sub>

---

## Key findings

| # | Finding | Evidence |
|---|---------|----------|
| 1 | **"Closed" looks like an automatic batch step, not real work.** Measuring until *Closed* overstates handling time ~6×. | Median time to close 39.9 days vs. time to resolve 6.7 days; only 0.2% of tickets closed < 14 days after resolution; 1,297 resolve-to-close gaps of 15.00 days (to two decimals) and a second cluster at 30 days; Saturday is the most frequent closure day (24%). Consistent with a scheduled batch close, to be confirmed with the system owner |
| 2 | **The process is standardised.** One "happy path" covers more than half of all tickets. | 181 variants; top 1 = 55.6%, top 10 = 87.7%; a simple model fits 95.9% of tickets (fitness 0.997, precision 0.889) |
| 3 | **"Wait" is associated with the slowest tickets.** | 27% of tickets; median time to resolve **19.8 vs. 2.9 days** with vs. without a *Wait* (6.8×) |
| 4 | **A long tail of tickets is never picked up quickly.** | Median pick-up 6 h, but 17% wait > 7 days and cause 77% of all pick-up time |
| 5 | **Rework multiplies resolution time.** | 19% of tickets repeat a core step; median time to resolve 3.2× longer overall (15.9 vs. 5.0 days), 3.7× among tickets without any *Wait* (8.2 vs. 2.2 days) |
| 6 | **2013 looks very different** and should be checked with the process owner. | Median TTR 3.1 d (2012) → 22 d (2013); share of tickets on *Wait* 21% → 54% |

### Recommendations
1. Report **time to resolve** instead of time to close.
2. Require a **reason code** for every *Wait* (customer / third party / internal) plus an automatic follow-up after 3 days.
3. **Escalate** tickets that are not taken in charge within 24 hours.
4. Reduce rework with a short **triage checklist** for assigning seriousness.

<table>
<tr>
<td><img src="figures/08_ttr_drivers.png" alt="Time to resolve by wait and rework"></td>
<td><img src="figures/06_bottlenecks.png" alt="Total ticket-days per step"></td>
</tr>
<tr>
<td><img src="figures/02_close_gap.png" alt="Gap between resolve and close"></td>
<td><img src="figures/09_trend.png" alt="Trend by year"></td>
</tr>
</table>

---

## Method

| Step | What | How |
|------|------|-----|
| 1 | Data cleaning | Parse timestamps, order events, remove 438 system duplicates (same activity logged twice within 60 s) |
| 2 | Data-quality check | Investigate the meaning of *Closed* before defining a KPI |
| 3 | Process discovery | Variant analysis; directly-follows graph; BPMN model with the **Inductive Miner** on the top 10 variants |
| 4 | Conformance checking | Token-based replay of all tickets on the discovered model (fitness, precision) |
| 5 | Performance analysis | Waiting time per transition, bottleneck ranking, pick-up time distribution |
| 6 | Root-cause analysis | Compare time to resolve for tickets with / without *Wait*, rework, upgrade, software anomaly; trend by year |

The full analysis with all outputs is in
[`notebooks/helpdesk_process_mining.ipynb`](notebooks/helpdesk_process_mining.ipynb).

<details>
<summary>Discovered BPMN model (top 10 variants)</summary>

![BPMN model](figures/05_bpmn_top10.png)
</details>

<details>
<summary>Why filter? The "spaghetti" model of all 4,580 tickets</summary>

![Spaghetti model](figures/04_spaghetti_dfg.png)
</details>

---

## Run it yourself

Requirements: Python 3.11+ and [Graphviz](https://graphviz.org/download/) (needed by pm4py to draw models).

```bash
git clone https://github.com/nguyenngocdangvyn2003-tech/helpdesk-process-mining.git
cd helpdesk-process-mining
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python data/download_data.py          # downloads and verifies the event log (3 MB)
jupyter notebook notebooks/helpdesk_process_mining.ipynb
```

## Project structure

```
helpdesk-process-mining/
├── data/
│   ├── download_data.py   # fetches the log from 4TU.ResearchData + MD5 check
│   └── raw/               # (not committed) finale.csv
├── figures/               # charts and process models used in this README
├── notebooks/
│   └── helpdesk_process_mining.ipynb
├── src/
│   └── helpdesk_pm.py     # loading, cleaning, case & transition tables
└── requirements.txt
```

## Limitations
- Case attributes (customer, product, …) are anonymised, so the analysis stays on the control-flow level.
- The log does not record *why* a ticket waits; the drivers above are correlations, not proven causes.
- Every ticket lasts ≥ 30 days end-to-end, so the published log is probably a filtered extract.
- Fitness/precision use token-based replay (fast approximation); alignments would be more exact.

## Data & credits
Polato, M. (2017). *Dataset belonging to the help desk log of an Italian Company.* University of Padova.
4TU.ResearchData. https://doi.org/10.4121/uuid:0c60edf1-6f83-4e75-9367-4c63b3e9d5bb
— used under the 4TU.ResearchData terms of use; the raw data is not redistributed in this repository.

Process mining with [pm4py](https://pm4py.fit.fraunhofer.de/) (Fraunhofer FIT, AGPL-3.0).
