# Sensor trust layer for low-cost aquaculture water-quality nodes

Code for the paper "Self-supervised fault detection, attribution and repair for low-cost IoT
water-quality sensors in aquaculture ponds" (Giridhararajan, Ravi Sekhar, Vasudevan).
Figure scripts are not included.

## Setup

    pip install -r requirements.txt
    python training/generate_aquaculture_dataset.py   # writes the 5-pond dataset + ground truth (seed 42)

### Public field records (Section 5.6)

The raw public datasets are not stored in this repository. Download them and place the files in one folder:

| Dataset | Files used | Download | Cite |
|---|---|---|---|
| IoT aquaponics fish-pond datasets (ESP32, Nigeria, 2021) | `IoTpond1.csv`, `IoTPond2.csv` ... `IoTPond12.csv` | https://www.kaggle.com/datasets/ogbuokiriblessing/sensor-based-aquaponics-fish-pond-datasets (DOI 10.34740/kaggle/dsv/2681778) | Udanor et al. (2022), Data in Brief 43, 108400, https://doi.org/10.1016/j.dib.2022.108400 |
| Aquaponic fish-pond water quality (Indonesia, 2023) | `pond_iot_2023_raw.csv` (raw), `pond_iot_2023.csv` (filtered) | https://data.mendeley.com/datasets/yd36bx6f8f (DOI 10.17632/yd36bx6f8f) | Siswanto et al. (2023), Data in Brief, 109248, https://doi.org/10.1016/j.dib.2023.109248 |

Rename the downloaded files to the names above if they differ. By default the scripts look for a folder
named `Real Datasets` two levels above this one:

    My PhD/
      Real Datasets/            <- the files above
      Aquacultur WS/
        Sensor_Trust_Paper/     <- this folder

or set `REAL_DATA_DIR=/path/to/folder`.
All results are written to `results/`.

## Script -> paper section

| Script | Paper | Output |
|---|---|---|
| trust/common.py | 3.1 clean reference stream, 3.2 fault model | (library) |
| trust/methods.py | 3.3-3.4 virtual sensors, hourly statistics, thresholds; 4.2 baselines | (library) |
| trust/repair.py | 3.5 fault-type classifier, 3.6 type-aware repair | (library) |
| trust/run_detection.py | 5.1 Table 4, Table 5, Fig. 2 data; 5.2 Table 6; 5.3 Fig. 4 data | detection_runs.csv, events_all.csv, threshold_sweep.csv, ablation_runs.csv, fault_types.csv |
| trust/run_downstream.py | 5.4 Table 7, Fig. 5 data; 5.5 Table 8 | recalibration.csv, downstream.csv, offset_trace.pkl |
| trust/run_conservative.py | 5.5 conservative-repair rows of Table 8 | downstream_conservative.csv |
| trust/check_extremes.py | 5.5 share of flagged hours with / without true alarm conditions | printed |
| real/load_real.py, real/prep.py | 5.6 Fig. 6 (implausible-reading shares, Udanor et al. 2022) | real_fault_prevalence.csv |
| real/run_real.py | 5.6 Table 9, 2023 raw record (Siswanto et al. 2023) | real_2023_runs_v2.csv |
| real/run_real_u7.py | 5.6 Table 9, 2021 pond 7 | real_U7_runs_v2.csv |
| real/run_real_filtered.py | 5.6 filtered 2023 record; saves the injected-fault benchmark | real_2023f_runs.csv, benchmark_2023_filtered/ |

Run order: generate the dataset, then `python trust/run_detection.py`, `python trust/run_downstream.py`,
`python trust/run_conservative.py`, `python trust/check_extremes.py`, `python real/prep.py`, and the
three `real/run_real*.py` scripts. All seeds are fixed. On a 2-core CPU the full set takes about
45 minutes; run one script at a time (LightGBM uses all cores).

`results/` already holds the CSVs produced for the manuscript, so the tables can be checked without rerunning.
