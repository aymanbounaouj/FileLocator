# R7 performance

Windows 11 and Python 3.14.5. Each synthetic corpus included six PDFs with 20 matches per PDF and one match per UTF-8 text file. Each scan ran three times. Times are wall-clock medians. Cold cache starts with cleared entries. Warm cache still checks source fingerprints.

| Documents | Matches | Direct | Cold cache | Warm cache | SQLite bytes | Peak parent memory |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | 214 | 7.30 s | 7.64 s | 0.27 s | 69,632 | 106.3 MiB |
| 1,000 | 1,114 | 35.85 s | 46.17 s | 2.15 s | 466,944 | 110.1 MiB |

The 100-document desktop run took 1.23 s to start, had a 63 ms maximum event-loop gap, and acknowledged cancellation in 96 ms. The 1,000-document run took 1.85 s to start, had a 109 ms maximum gap, and acknowledged cancellation in 87 ms. Direct, cold and warm hit locations and result contents matched in both workloads.

Measurements describe this mixed synthetic workload during R7 development. The memory column excludes parser children. Disk, documents, OCR, concurrent application activity and filesystem caching affect results.

```text
python scripts/benchmark.py --files 100 --rounds 3 --mixed --gui
python scripts/benchmark.py --files 1000 --rounds 3 --mixed --gui
```
