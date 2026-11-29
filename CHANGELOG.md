# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-11-29

### Added
- `memoryaudit` package: run the COF / NIMS / CSST scenarios against an agent
  and produce a reproducible scorecard.
- Two agent modes: `baseline` (keyword-retrieval reference) and
  `command:<cmd>` (any program that reads a prompt on stdin and writes an
  answer on stdout).
- Reports record the exact agent spec, dataset SHA-256 hashes, a UTC timestamp
  and a schema version; an SVG badge can be generated from any report.
- Datasets ship inside the wheel, with a CI check that fails if the packaged
  copy drifts from `benchmarks/dataset`.
- Word-boundary phrase matching: plain substring matching failed a perfect
  agent because the stale trap `npm` matched inside the correct answer `pnpm`.
