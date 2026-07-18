# Indonesia Earthquake Analysis (2015-2026)

An end-to-end exploratory analysis of eleven and a half years of significant seismicity
(M >= 4.5) across the Indonesian archipelago, built on the public USGS earthquake
catalog. The project covers automated data collection, statistical characterization
of the earthquake population (including a Gutenberg-Richter b-value fit), and
geospatial visualization that traces the region's subduction zones using nothing
but the event locations themselves.

**Author:** Muhamad Yoga Ibrahim

## Why Indonesia

Indonesia sits on the most seismically active stretch of the Pacific Ring of Fire.
The Indo-Australian Plate converges with the Sunda Plate at 6-7 cm per year along
the Sunda (Java) Trench, while the east of the country is a complex collision zone
between the Eurasian, Australian, Pacific, and Philippine Sea plates. The result:
roughly 850-1,100 earthquakes of magnitude 4.5 or greater every year in this region
alone, from shallow megathrust events near the trench to some of the deepest
earthquakes on Earth (600+ km) beneath the Banda Sea. This makes Indonesia an ideal
natural laboratory for earthquake statistics, and understanding this activity has
direct human stakes, as the 2018 Palu earthquake and tsunami tragically showed.

## Data

- **Source:** [USGS FDSN Event Web Service](https://earthquake.usgs.gov/fdsnws/event/1/)
  (free, no API key required)
- **Region:** bounding box 11S-6N, 95E-141E, which covers the Indonesian archipelago
  and its immediate surroundings (the fringes of the southern Philippines and
  Timor-Leste fall inside the box)
- **Period:** January 2015 through July 2026
- **Magnitude floor:** M 4.5 (the catalog is complete at this level for the region)
- **Snapshot:** 10,294 events, committed at `data/indonesia_earthquakes.csv` (~1.9 MB)
  so the analysis is reproducible without hitting the API

The USGS API caps responses at 20,000 events per request, so `src/fetch_data.py`
downloads the catalog in one-year chunks, concatenates them, deduplicates by event
ID, and writes a single combined snapshot.

## Key findings

- **10,294 events (M >= 4.5)** between 2015-01-01 and 2026-07-18, averaging
  **868 events per full year**.
- **2019 was the busiest year (1,141 events)**, driven by intense activity in the
  Molucca Sea and Banda Sea (three M >= 7.1 events that year); 2016 was the
  quietest (681).
- **The largest event in the catalog is the M 7.8 of 7 June 2026** (25 km SW of
  Kablalan, Mindanao, in the Philippine corner of the study box, depth 57 km); its
  aftershock sequence made June 2026 the busiest single month on record here
  (233 events). Within Indonesia proper the largest is the **M 7.6 Tanimbar
  Islands earthquake of 9 January 2023** (depth 105 km). The catalog also captures
  the destructive **M 7.5 Palu (Sulawesi) earthquake of 28 September 2018**, which
  triggered a tsunami and soil liquefaction that killed over 4,000 people.
- **The frequency-magnitude distribution follows the Gutenberg-Richter law with a
  fitted b-value of 1.07 +/- 0.02** (least squares; the Aki maximum-likelihood
  estimate is 1.26). A b-value close to 1 is the textbook value for tectonic
  regions: each one-unit step down in magnitude brings roughly ten times more
  earthquakes.
- **Depth structure mirrors the subduction geometry:** 69% of events are shallow
  (< 70 km), 28% intermediate (70-300 km), and 3.4% deep (> 300 km). The depth
  histogram is bimodal, with a secondary peak near 500-600 km produced by the
  steeply dipping slab beneath the Banda and Flores Seas, one of the few places on
  Earth where earthquakes occur that deep.

## Figures

### Epicenter map: the subduction zones drawn by earthquakes alone

![Spatial map](reports/figures/spatial_map.png)

No basemap is used, yet the coastlines of the Sunda arc emerge on their own: events
deepen (darken) from the Sunda Trench northeastward beneath Sumatra, Java, and the
Banda Sea, imaging the subducting slab in map view.

### Events per year

![Events per year](reports/figures/events_per_year.png)

Annual counts fluctuate between roughly 680 and 1,140 with no long-term trend; the
2018-2019 peak reflects the Lombok sequence, Palu, and the Molucca Sea swarms.

### Magnitude distribution

![Magnitude distribution](reports/figures/magnitude_distribution.png)

Event counts fall off exponentially with magnitude, which is exactly the
Gutenberg-Richter behavior quantified in the next figure.

### Gutenberg-Richter relation

![Gutenberg-Richter](reports/figures/gutenberg_richter.png)

The cumulative frequency-magnitude curve is linear on a log scale across three
orders of magnitude, with a fitted b-value of 1.07 +/- 0.02.

### Depth structure

![Depth profile](reports/figures/depth_profile.png)

The depth distribution is bimodal (shallow crustal events plus a deep cluster from
the Banda slab), and large-magnitude events occur across the full depth range.

### Monthly activity

![Monthly activity](reports/figures/monthly_activity.png)

The 12-month rolling mean stays near 60-90 events per month; the sharp spikes are
aftershock sequences (Lombok/Palu 2018, Molucca Sea 2019, Mindanao 2026) rather
than any seasonal pattern.

### Strongest events

The ten strongest events are exported to [`reports/top_events.csv`](reports/top_events.csv).
Top five:

| Date (UTC) | Magnitude | Place | Depth (km) |
|---|---|---|---|
| 2026-06-07 | 7.8 | 25 km SW of Kablalan, Philippines | 57 |
| 2023-01-09 | 7.6 | Tanimbar Islands, Indonesia | 105 |
| 2018-09-28 | 7.5 | 72 km N of Palu, Indonesia | 20 |
| 2026-04-01 | 7.4 | 129 km ESE of Bitung, Indonesia | 35 |
| 2017-01-10 | 7.3 | 189 km SSE of Tabiauan, Philippines | 627 |

## How to run

```bash
pip install -r requirements.txt

# 1. Fetch the catalog from the USGS API (writes data/indonesia_earthquakes.csv)
python src/fetch_data.py

# 2. Run the analysis (writes figures to reports/figures/ and reports/top_events.csv)
python src/analysis.py
```

A committed data snapshot is included, so step 1 is optional unless you want to
refresh the catalog.

## Project structure

```
indonesia-earthquake-analysis/
|-- data/
|   `-- indonesia_earthquakes.csv    # combined USGS snapshot (10,294 events)
|-- src/
|   |-- fetch_data.py                # chunked USGS API download
|   `-- analysis.py                  # statistics + all figures
|-- reports/
|   |-- top_events.csv               # ten strongest events
|   `-- figures/                     # six generated charts
|-- requirements.txt
`-- README.md
```

## Glossary

- **Subduction:** the process where one tectonic plate slides beneath another and
  sinks into the mantle. Subduction zones generate the planet's largest earthquakes
  and, when the seafloor moves abruptly, tsunamis.
- **b-value:** the slope of the Gutenberg-Richter frequency-magnitude relation
  log10 N = a - bM. A b-value of 1.0 means magnitude 5 events are ten times more
  frequent than magnitude 6 events; deviations from 1 can indicate differences in
  stress or monitoring completeness.
- **Hypocenter depth:** the depth at which the rupture starts. Events are
  conventionally classed as shallow (< 70 km), intermediate (70-300 km), or deep
  (> 300 km); only subducted slabs remain brittle enough to break below 300 km.
- **Ring of Fire:** the belt of subduction zones encircling the Pacific Ocean,
  responsible for about 90 percent of the world's earthquakes.

## Data credit

Earthquake data courtesy of the U.S. Geological Survey (USGS) Earthquake Hazards
Program. This project is for portfolio and educational purposes.
