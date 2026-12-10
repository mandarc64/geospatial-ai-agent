# Recorded native Windows validation

## Recorded results (December 9, 2026)

- Imported **16,134** US small, medium and large airports.
- **70 tests passed**, including the two PostGIS integration cases. A separate Streamlit AppTest confirmed explicit-coordinate direct searches and session persistence.
- **15/15 acceptance cases passed**: three repetitions of three model-backed searches and two host-rejected requests. This measures the complete guarded pipeline, not model-only accuracy.
- Sacramento, 50 km: **47 airports**. San Francisco, nearest five: **KSFO, KOAK, CA35, KHWD, KHAF**. Los Angeles, 10 miles (16.09344 km): **zero airports** in the filtered snapshot.
- A separate GeographicLib calculation over all imported points matched all three result sets; returned distances agreed within 1 mm.
- Nine warm model-backed requests took **1.04–1.37 seconds** in the recorded run; host rejections did not call the model. These are single-machine observations, not a general benchmark.
- The radius query used `airports_geog_idx` via a Bitmap Index Scan and Bitmap Heap Scan. The captured radius-filter plan took **6.597 ms** excluding planning; it does not measure the full sorted UI query.
- The reader role was denied a write even after turning the transaction read-only default off. Its table privileges provide the enforcement.
- Real radius and nearest maps were inspected in the browser; the downloaded nearest-result CSV matched the five recorded identifiers. Stop/restart and repeat setup were checked.

Hardware: Intel Core i7-14700K, 20 physical/28 logical cores, 31.7 GiB RAM; model inference forced to CPU with a 4096-token context. Runtime: Python 3.12.16, PostgreSQL 18.6, PostGIS 3.7.0, Ollama 0.40.21, llama3.2:3b Q4_K_M. Direct dependencies are pinned and the complete installed versions appear in `requirements.lock.txt`.

Data SHA-256: `f936b228812bb74ade92d0e07e9d1a2ebd45ace1840d366035c032eefc961801`.
Model digest: `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72`.


The frozen input, raw results, model digest and plan are in [evidence](../evidence). The Docker workflow records a separate clean-runner validation; these native timings do not describe a container benchmark.
