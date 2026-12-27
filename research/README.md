# The study behind Slow Siren

[PROTOCOL.md](PROTOCOL.md) was frozen on 27 December 2026 and registered as [osf.io/hmsvr](https://osf.io/hmsvr) before the locked data were downloaded. [FROZEN.sha256](FROZEN.sha256) holds the hashes. The scripts keep the Indonesian names they had when they were frozen.

| Script | What it does |
|---|---|
| [unduh.py](scripts/unduh.py) | downloads the records from the four city portals |
| [muat.py](scripts/muat.py) | loads them and defines the calls |
| [ols.py](scripts/ols.py) | regression with place and hour effects and clustered errors |
| [definisi.py](scripts/definisi.py) | looks for changes of clock or code |
| [internal.py](scripts/internal.py) | New York and San Francisco, not preregistered |
| [terkunci.py](scripts/terkunci.py) | Cincinnati and Los Angeles, the single confirmatory run |
| [eksplorasi.py](scripts/eksplorasi.py) | analyses added after that run |
| [tabel1.py](scripts/tabel1.py) and [gambar.py](scripts/gambar.py) | table of characteristics and figures |

[results](results) holds every estimate as JSON, and the late share of each ZIP code with at least 20 calls in both years. No record of a single call is stored here.
