# Data sources and credit

This project analyzes **ME-AD v1**, recorded by Giulio Giacomuzzo, Alberto Dalla Libera, Daichi Arimizu, Yuto Hachiya, Shinya Tsuruta, Koji Wakimoto, Toshiyuki Kuriyama, and Diego Romeres. The robot, fault experiment, and recordings are theirs. I wrote a separate analysis of the data; this is not the official ME-AD benchmark.

- Dataset: [ME-AD v1 on Zenodo](https://doi.org/10.5281/zenodo.20817531) (2026). The record gives the full author list, download, and **CC BY-SA 4.0** license.
- Dataset overview: [Mitsubishi Electric Research Laboratories](https://www.merl.com/research/downloads/ME-AD).
- Method paper: Giacomuzzo et al., [*Anomaly Detection in Industrial Robotics: A Novel Dataset and Benchmark Method*](https://doi.org/10.1016/j.rcim.2026.103453), *Robotics and Computer-Integrated Manufacturing* (2026).

The results and prepared cycles in this release are **derived from ME-AD**. They keep the dataset attribution and CC BY-SA 4.0 terms. The raw recordings are downloaded directly from Zenodo by the app. My preprocessing and motion-group choices are described in the README and `RESEARCH_NOTEBOOK.md`.

The full ME-AD ZIP is about 10.8 GB. The app's Download button fetches just the raw CSV ranges it uses (about 2.5 GB), verifies each imported member with the ZIP CRC, and stores them under `Robot-Wear-Data/downloads/raw_ranges`. `download_data.py` can fetch the full ZIP and verify the MD5 shown on the Zenodo record. The prepared `cache/*.npz` files in the Windows release make the signal explorer work without fetching the raw files first.
