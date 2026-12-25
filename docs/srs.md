# AI-Powered CCTV Video Forensics with Tamper-Evident Digital Evidence Verification and Chain of Custody

| | |
|---|---|
| **Document set** | Tools + SRS + Module Specifications + Dataset Plan + Build Plan |
| **Version** | 1.0 (Baseline), with revision notes in Appendix 1 |
| **Date** | 19 December 2026 |
| **Style** | IEEE/ISO/IEC 29148 (SRS), ISO/IEC 25010 (quality model) |

## Table of contents

- Part A: Project Overview, Scope, Key Design Decisions
- Part B: Standards and Guidelines Followed
- Part C: Complete Tool and Technology Selection
- Part D: Software Requirements Specification (SRS)
- Part E: System Architecture and Data Design
- Part F: Module-by-Module Build Documents (M0 - M12)
- Part G: Dataset Plan (sources, how to build, minimum sizes, labelling)
- Part H: Model Training and Evaluation Plan
- Part I: Testing Strategy
- Part J: Security, Privacy and Legal Notes
- Part K: Build Roadmap (week by week, "one by one")
- Part L: Repository Structure and Engineering Standards
- Part M: Risks, Limitations, Honest Claims
- Part N: Deliverables Checklist and Traceability Matrix
- Appendix 1: Revision notes (implementation decisions after the baseline)

---

# PART A - PROJECT OVERVIEW, SCOPE, KEY DESIGN DECISIONS

## A.1 Purpose

A single web application where an investigator uploads a CCTV video and gets:

1. a SHA-256 fingerprint of the original file (integrity anchor),
2. an AI + signal-analysis report showing WHERE (timestamps) the video shows signs of manipulation: deleted frames, inserted/duplicated frames, re-encoding/splicing, copy-move or inpainting edits,
3. a tamper-evident chain-of-custody log (upload, access, analysis, verification, export) that can itself be verified for tampering,
4. a downloadable forensic report (PDF) + verifiable log export.

## A.2 In Scope

- Single website (one web UI + one backend API). No separate portals.
- Upload evidence, analyse, view results, re-verify integrity, view custody log, export report.
- Hash generation/verification, hash-chained audit log, digital signatures.
- Metadata/container forensics (FFmpeg/ffprobe).
- Temporal analysis (frame drops, duplicates, discontinuities).
- CNN-based visual tamper detection (OpenCV + PyTorch).
- Timeline visualisation of suspicious timestamps.

## A.3 Out of Scope (as per the requirement)

- NO role-based access control (no admin/investigator/viewer roles).
- NO multi-portal design. One website only.
- NO live-stream/real-time CCTV analysis (file-based only).
- NO deepfake face-swap detection as a core goal (optional future work).
- NO claim of legal proof of authenticity (see Part M).

## A.4 KEY DESIGN DECISIONS (read these first)

- **D1. NO LOGIN, BUT CUSTODY STILL NEEDS "WHO".** Because there is no RBAC, the app has no user accounts. Instead, every action form asks for an "Operator Name" and "Case ID" (free text, remembered in the browser session). These are written to the custody log together with IP address, user-agent and server timestamp. Limitation: identity is self-declared, not authenticated. State this clearly in the report and viva. (If later required, simple API-key or single shared password can be added without changing the design.)
- **D2. HASH PROVES INTEGRITY ONLY FROM THE MOMENT OF UPLOAD.** It cannot prove the video was untampered before upload. That is exactly why the AI analysis exists. Say this explicitly in all documents.
- **D3. THE AI GIVES "INDICATORS OF POSSIBLE MANIPULATION", NOT PROOF.** Output is risk scores + explanations (Low / Medium / High), never "this is fake".
- **D4. EVIDENCE IS IMMUTABLE.** The original uploaded file is stored read-only and never modified. All analysis runs on working copies/derived data.
- **D5. TAMPER-EVIDENT, NOT TAMPER-PROOF.** The audit log uses a hash chain + digital signatures + exportable checkpoints so any edit/deletion of log history is detectable.

---

# PART B - STANDARDS AND GUIDELINES FOLLOWED

## Digital evidence handling

- ISO/IEC 27037:2012: Identification, collection, acquisition, preservation of digital evidence
- ISO/IEC 27041/27042/27043: Investigation assurance, analysis/interpretation, investigation principles
- NIST SP 800-86: Guide to Integrating Forensic Techniques into Incident Response
- SWGDE: Best practices for video/image authentication and digital & multimedia evidence handling

## Cryptography

- FIPS 180-4: SHA-256
- FIPS 186-5 / RFC 8032: Ed25519 digital signatures
- RFC 3161: Trusted timestamping (optional enhancement)
- RFC 8785: JSON Canonicalisation (for stable hashing of log rows)

## Software engineering

- ISO/IEC/IEEE 29148: Requirements engineering (SRS structure)
- ISO/IEC 25010: Product quality model (NFR categories)
- OWASP ASVS (L1/L2) and OWASP Top 10 for web security
- OpenAPI 3.1 API contract
- Semantic Versioning, Conventional Commits, 12-Factor App

## Legal (India: verify with a legal professional before real-world use)

- Bharatiya Sakshya Adhiniyam, 2023 (BSA): the law that replaced the Indian Evidence Act, 1872, including the provisions on admissibility of electronic records and the accompanying certificate that records the hash value. Include a "hash value + method" field in the generated report so it can support such a certificate.
- Information Technology Act, 2000; Digital Personal Data Protection Act, 2023 (CCTV footage may contain personal data).

---

# PART C - COMPLETE TOOL AND TECHNOLOGY SELECTION

All are free/open source unless stated. Pin exact versions in lock files.

## C.1 Languages and Runtime

- Python 3.11+: backend, ML, forensics
- TypeScript 5.x: frontend
- SQL (PostgreSQL dialect)

## C.2 Backend / API

- FastAPI: REST API, auto OpenAPI/Swagger docs
- Uvicorn + Gunicorn: ASGI server
- Pydantic v2: request/response validation
- SQLAlchemy 2.x + Alembic: ORM + migrations
- Celery + Redis: background jobs (analysis takes minutes). Lighter alternative for a student build: RQ + Redis, or FastAPI BackgroundTasks for the MVP.
- python-multipart / aiofiles: chunked large-file upload
- cryptography (PyCA): Ed25519 signing, HMAC
- hashlib (stdlib): SHA-256 (streamed; also compute SHA-512 optionally)
- python-magic: true file-type detection (not just extension)
- structlog: structured JSON logging

## C.3 Video / Computer Vision / Forensics

- FFmpeg 6+ and ffprobe: container/codec/packet/frame metadata, re-encode for dataset generation, frame extraction
- OpenCV 4.x (cv2): frame reading, frame differencing, optical flow, SSIM-like metrics, noise residuals, heatmaps
- NumPy, SciPy: signal processing, outlier detection
- scikit-image: SSIM, image metrics
- imagehash: perceptual hashes (dHash/pHash) for duplicate frames
- PyAV (optional): Python bindings for FFmpeg (packet-level access)
- Tesseract OCR or PaddleOCR: read burned-in CCTV date/time overlay (very valuable CCTV-specific check)
- MediaInfo (optional): secondary metadata cross-check

## C.4 Deep Learning

- PyTorch 2.x + torchvision: CNN training/inference
- timm (optional): pretrained backbones (ResNet18/EfficientNet-B0)
- Albumentations: augmentation
- scikit-learn: metrics, splits, calibration
- Grad-CAM (pytorch-grad-cam): explainability heatmaps
- ONNX Runtime (optional): faster CPU inference in production
- MLflow (or Weights & Biases): experiment tracking
- DVC: dataset and model versioning
- Jupyter / VS Code: experiments
- Hardware: NVIDIA GPU with >= 8 GB VRAM for training. If unavailable use Google Colab / Kaggle notebooks (free GPU) for training only; inference can run on CPU.

## C.5 Frontend (single website)

- React 18 + Vite + TypeScript
- Tailwind CSS (or MUI)
- Axios / TanStack Query: API calls, polling job status
- Video.js or native HTML5 `<video>`: evidence player with seek-to-timestamp
- Recharts / Chart.js: suspicion-score timeline chart
- react-dropzone: drag-and-drop upload with progress
- tus-js-client (optional): resumable uploads for large files

## C.6 Data Storage

- PostgreSQL 16: metadata, analysis results, audit log
- Evidence file store: local disk (read-only permissions) for MVP; MinIO (S3-compatible, object lock/WORM) for "industry grade"
- Redis: job queue + cache

## C.7 Report Generation

- ReportLab or WeasyPrint: PDF forensic report
- Jinja2: report templates
- qrcode (optional): QR code carrying the report hash

## C.8 DevOps / Quality / Security

- Git + GitHub/GitLab: version control, branch protection
- Docker + Docker Compose: reproducible environment (api, worker, db, redis, web, minio)
- GitHub Actions: CI (lint, test, build, security scan)
- Ruff + Black + isort: Python lint/format
- mypy: static typing
- ESLint + Prettier: frontend lint/format
- pre-commit: local hooks
- pytest + pytest-cov + hypothesis: unit/property tests
- Playwright: end-to-end UI tests
- Locust or k6: load test
- Bandit, pip-audit, npm audit, Trivy: security/dependency/container scans
- Nginx (reverse proxy) + Let's Encrypt (TLS) for deployment
- Prometheus + Grafana (optional): monitoring

## C.8b Documentation and Design

- Markdown + MkDocs (optional)
- draw.io / PlantUML / Mermaid: UML, ER, architecture diagrams
- Swagger UI (built into FastAPI)
- Figma (optional): UI wireframes

---

# PART D - SOFTWARE REQUIREMENTS SPECIFICATION (SRS)

## D.1 INTRODUCTION

### D.1.1 Purpose

This SRS defines the functional and non-functional requirements of the "AI-Powered CCTV Video Forensics with Tamper-Evident Digital Evidence Verification and Chain of Custody" system (hereafter "the System").

### D.1.2 Intended Audience

Developers, project guide/evaluators, testers, forensic practitioners.

### D.1.3 Product Scope

A web application that ingests CCTV video files, fixes their cryptographic fingerprint, maintains a tamper-evident custody log, detects possible manipulation via AI and signal analysis, and produces a forensic report.

### D.1.4 Definitions

- **Evidence item**: one uploaded video file plus its metadata.
- **Chain of custody (CoC)**: chronological record of every action on evidence.
- **Hash chain**: each log entry contains the hash of the previous entry.
- **Tamper indicator**: a measurable anomaly suggesting possible manipulation.
- **Suspicion score**: 0.0-1.0 value per time window; mapped to Low/Med/High.
- **GOP**: Group of Pictures (I/P/B frame structure).
- **PTS/DTS**: presentation/decoding time stamps.

### D.1.5 References

See Part B.

## D.2 OVERALL DESCRIPTION

### D.2.1 Product Perspective

Standalone, self-hostable web system: React SPA -> FastAPI -> workers -> PostgreSQL + evidence storage.

### D.2.2 Product Functions (summary)

Upload & hash | Metadata forensics | Temporal analysis | CNN tamper detection | Fusion & timeline | Custody log | Re-verification | Report.

### D.2.3 User Class (single, no roles)

"Investigator/Operator": anyone using the website. Technical knowledge: basic. No authentication (Design decision D1).

### D.2.4 Operating Environment

- Server: Linux (Ubuntu 22.04/24.04 LTS), Docker 24+, 8 GB RAM min (16 GB recommended), 4+ CPU cores, optional NVIDIA GPU.
- Client: latest Chrome, Edge, Firefox, Safari.

### D.2.5 Constraints

- File-based analysis; typical CCTV formats: MP4, AVI, MKV, MOV, and DVR formats convertible by FFmpeg (e.g., .dav may need vendor converter).
- Max upload size configurable (default 4 GB).
- Analysis is probabilistic.

### D.2.6 Assumptions and Dependencies

- FFmpeg is installed; trained model weights are available.
- Server clock is synchronised via NTP (important for log timestamps).

## D.3 SPECIFIC FUNCTIONAL REQUIREMENTS

ID scheme: `FR-<module>-<nn>`. Priority: **M** = Must, **S** = Should, **C** = Could.

### Evidence Ingestion and Integrity (Module M1)

- **FR-ING-01 (M)** The system shall allow upload of a video file through the web UI via drag-and-drop or file picker, with progress indication.
- **FR-ING-02 (M)** The system shall validate file type by content signature (magic bytes) and by FFmpeg decodability, and reject non-video files.
- **FR-ING-03 (M)** The system shall compute SHA-256 of the file as a stream while it is received, without loading it fully into memory.
- **FR-ING-04 (M)** The system shall re-read the stored file and recompute SHA-256 to confirm that the stored copy equals the received copy (write verification).
- **FR-ING-05 (M)** The system shall store the original file read-only and never alter it.
- **FR-ING-06 (M)** The system shall record: evidence ID (UUID), original filename, size, MIME type, SHA-256, upload timestamp (UTC), operator name, case ID, client IP, user-agent.
- **FR-ING-07 (S)** The system shall also compute SHA-512 (or SHA3-256) as a secondary hash.
- **FR-ING-08 (S)** The system shall detect duplicate uploads by hash and tell the user the evidence already exists (still log the attempt).
- **FR-ING-09 (C)** Resumable chunked upload for files > 1 GB.

### Metadata and Container Forensics (M2)

- **FR-MET-01 (M)** Extract container/codec/stream metadata (format, codec, profile, resolution, frame rate, bitrate, duration, creation_time, encoder tag, timecode) via ffprobe.
- **FR-MET-02 (M)** Extract per-packet/frame timing (pts, dts, duration, key-frame flag, pict_type, size).
- **FR-MET-03 (M)** Flag indicators: encoder tags of known editing software (e.g., Lavf/Lavc, HandBrake, Adobe, etc.), creation_time later than modification time, missing/stripped metadata, container vs stream duration mismatch, variable frame rate in a nominally constant rate camera, abnormal edit lists.
- **FR-MET-04 (S)** Compare metadata to a configurable "camera profile" (expected codec, fps, resolution) when supplied.

### Temporal Integrity Analysis (M3)

- **FR-TMP-01 (M)** Detect timestamp gaps: inter-frame PTS interval greater than a configurable multiple (default 1.5x) of the median interval.
- **FR-TMP-02 (M)** Detect duplicated/frozen frames using frame difference and perceptual hash similarity.
- **FR-TMP-03 (M)** Detect abrupt visual discontinuities (possible deleted segments) using robust outlier detection (median + MAD) on frame-difference / optical-flow magnitude signals.
- **FR-TMP-04 (M)** Analyse GOP structure; flag irregular I-frame spacing and anomalies suggesting re-encoding or cut-and-join.
- **FR-TMP-05 (S)** OCR the burned-in date/time overlay (if present) and flag non-monotonic or jumping clock values.
- **FR-TMP-06 (S)** Detect frame reordering/insertion via forward/backward consistency checks.
- **FR-TMP-07 (M)** Output each finding with start time, end time, frame indices, type, confidence and a human-readable explanation.

### CNN Visual Tamper Detection (M4)

- **FR-CNN-01 (M)** Extract frames/patches with FFmpeg/OpenCV at configurable sampling.
- **FR-CNN-02 (M)** Run a trained CNN that classifies each frame/patch as authentic or manipulated and returns a probability.
- **FR-CNN-03 (M)** Aggregate patch/frame outputs into per-second window scores.
- **FR-CNN-04 (S)** Produce Grad-CAM heatmaps for the top suspicious frames showing which region triggered the detection.
- **FR-CNN-05 (S)** Run a temporal model (1D-CNN/light LSTM) over frame-difference feature sequences to classify discontinuity events.
- **FR-CNN-06 (M)** Record model name, version and weight SHA-256 in every report.

### Fusion, Scoring and Timeline (M5)

- **FR-FUS-01 (M)** Combine metadata, temporal and CNN evidence into a per-second suspicion score (0-1) using documented, configurable weights.
- **FR-FUS-02 (M)** Map scores to Low (< 0.35), Medium (0.35-0.65), High (> 0.65) (thresholds configurable and tuned on validation data).
- **FR-FUS-03 (M)** Merge adjacent suspicious windows into "events" with start/end timestamps.
- **FR-FUS-04 (M)** Provide an overall verdict: "No indicators found" / "Possible manipulation indicators found" with reasons. Never "authentic" or "forged" as an absolute statement.

### Chain of Custody and Audit Log (M6)

- **FR-COC-01 (M)** Record an append-only log entry for: UPLOAD, HASH_VERIFIED, VIEW, ANALYSIS_STARTED, ANALYSIS_COMPLETED, VERIFY_INTEGRITY, REPORT_GENERATED, LOG_EXPORTED, DOWNLOAD (original/derived), FAILED_ACTION.
- **FR-COC-02 (M)** Each entry contains: sequence no., entry ID, evidence ID, action, operator name, case ID, UTC timestamp, IP, user-agent, details (JSON), previous_entry_hash, entry_hash.
- **FR-COC-03 (M)** entry_hash = SHA-256(previous_entry_hash || canonical_JSON(entry fields)). First entry uses a fixed genesis hash.
- **FR-COC-04 (M)** Each entry shall be digitally signed (Ed25519) with a server key stored outside the database.
- **FR-COC-05 (M)** The database shall reject UPDATE and DELETE on the log table (triggers + restricted DB role).
- **FR-COC-06 (M)** The system shall provide "Verify Log Integrity" that recomputes the whole chain and signatures and reports the first broken entry.
- **FR-COC-07 (S)** Periodic checkpoint: publish the latest chain-head hash (signed) to an exportable checkpoint file (and optionally RFC 3161 timestamp authority) so even whole-database replacement is detectable.
- **FR-COC-08 (M)** Export the evidence's custody log as JSON and PDF, plus a standalone verifier script/page so a third party can validate it offline.

### Verification (M7)

- **FR-VER-01 (M)** The user can re-verify any stored evidence: recompute SHA-256 and compare with the recorded value; display MATCH / MISMATCH.
- **FR-VER-02 (M)** The user can upload a "suspect copy" of the video and the system shall compare its hash with the registered original and state whether it is bit-identical.
- **FR-VER-03 (M)** Every verification attempt (success or failure) is logged.
- **FR-VER-04 (S)** Scheduled background re-verification (e.g., daily) of all evidence, logging results.

### Reporting (M8)

- **FR-REP-01 (M)** Generate a PDF report: case/evidence details, hashes + method, metadata findings, temporal findings, CNN findings, suspicious timeline, thumbnails/heatmaps of flagged frames, custody log summary, model versions, tool versions, limitations statement.
- **FR-REP-02 (M)** Include report's own SHA-256 and log it.
- **FR-REP-03 (S)** Provide a template section aligned with a Section 63 BSA-style certificate (hash value, algorithm, operator, date/time).

### Web Interface (M9)

- **FR-UI-01 (M)** One-page web app with sections: Upload, Evidence List, Evidence Detail (player + timeline + findings), Custody Log, Verify.
- **FR-UI-02 (M)** Clicking a suspicious event seeks the video player to that time.
- **FR-UI-03 (M)** Show analysis progress/status (queued, running %, done, failed).
- **FR-UI-04 (S)** Side-by-side frame viewer (frame before vs after the suspected cut).
- **FR-UI-05 (M)** Operator name and case ID captured with each action (Design D1).

### Administration / Housekeeping (M10)

- **FR-ADM-01 (S)** Health endpoint, version endpoint, model info endpoint.
- **FR-ADM-02 (S)** Configurable thresholds and limits via environment variables.
- **FR-ADM-03 (C)** Retention policy settings (evidence is never auto-deleted; deletion, if ever enabled, must itself be logged).

## D.4 EXTERNAL INTERFACE REQUIREMENTS

- **D.4.1 User Interface:** responsive web UI, keyboard accessible, WCAG 2.1 AA target for colour contrast and focus handling.
- **D.4.2 Software Interfaces:** FFmpeg/ffprobe (subprocess), PostgreSQL, Redis, object/file store, PyTorch model files.
- **D.4.3 Communication:** HTTPS (TLS 1.2+), JSON over REST, multipart upload.

## D.5 NON-FUNCTIONAL REQUIREMENTS (ISO/IEC 25010 aligned)

### Performance

- **NFR-PERF-01** Hashing throughput >= 100 MB/s on SSD server (I/O bound).
- **NFR-PERF-02** Full analysis of a 5-minute 1080p/25fps clip within 10 minutes on CPU-only reference machine; within 3 minutes with GPU.
- **NFR-PERF-03** UI pages load < 2 s; API p95 < 500 ms (excluding upload/analysis).

### Reliability

- **NFR-REL-01** Failed analysis jobs are retried up to 2 times and never corrupt evidence. Jobs are idempotent.
- **NFR-REL-02** Database backups daily; restore tested.

### Security

- **NFR-SEC-01** TLS in transit; evidence directory read-only for the app user.
- **NFR-SEC-02** Input validation on all fields; upload size/type limits; safe filename handling (store as UUID, keep original name as metadata).
- **NFR-SEC-03** FFmpeg invoked with argument lists (no shell), timeouts and resource limits (prevents command injection and decompression bombs).
- **NFR-SEC-04** Private signing key stored in env/secret file/KMS, never in DB or git.
- **NFR-SEC-05** Rate limiting; security headers (CSP, HSTS, X-Content-Type-Options); CORS restricted.
- **NFR-SEC-06** Dependency and container vulnerability scans in CI.

### Integrity / Auditability

- **NFR-INT-01** 100% of evidence actions produce a log entry (or the action fails).
- **NFR-INT-02** Log verification detects any single-bit modification of any entry.

### Usability

- **NFR-USA-01** A first-time user completes upload -> result in <= 5 clicks.
- **NFR-USA-02** Plain-language explanations for every finding.

### Maintainability

- **NFR-MNT-01** >= 80% unit test coverage on core forensic/crypto modules.
- **NFR-MNT-02** Linted, typed, documented code; modular detector plug-in design (each detector implements a common interface).

### Portability

- **NFR-POR-01** Entire stack runs with `docker compose up`.

### Scalability

- **NFR-SCA-01** Workers scale horizontally (add more worker containers).

### Explainability / Scientific validity

- **NFR-XAI-01** Each finding links to measurable evidence (numbers, frames, heatmaps).
- **NFR-XAI-02** Reported detector accuracy comes from a held-out test set (Part H) and is quoted in the report.

## D.6 DATA REQUIREMENTS

See Part E.3 (database schema).

## D.7 USE CASES

- **UC-01** Upload evidence and get hash receipt.
- **UC-02** Run analysis and view suspicious timeline.
- **UC-03** Verify integrity of stored evidence (re-hash).
- **UC-04** Compare a suspect copy against the original.
- **UC-05** View/verify custody log; export log.
- **UC-06** Generate and download forensic report.

**UC-01 main flow:** operator enters name + case ID -> selects file -> system validates -> streams, hashes, stores read-only -> verifies write -> logs UPLOAD + HASH_VERIFIED -> shows receipt (evidence ID, SHA-256, time).
*Alternate:* invalid file -> rejected + FAILED_ACTION logged; duplicate hash -> informs user.

**UC-02 main flow:** operator presses Analyse -> job queued -> M2, M3, M4 run -> M5 fuses -> results saved -> UI shows timeline/events; ANALYSIS_* logged.

**UC-03:** operator presses Verify -> system re-hashes -> MATCH/MISMATCH shown -> VERIFY_INTEGRITY logged.

## D.8 ACCEPTANCE CRITERIA (project-level)

- **AC-1** Upload of a 1 GB file produces a correct SHA-256 (matches `sha256sum`).
- **AC-2** Modifying one byte of stored file makes Verify return MISMATCH.
- **AC-3** Editing any row in the log table (via DB superuser) makes Verify Log report the exact broken entry.
- **AC-4** On the held-out test set the system meets the targets in H.6.
- **AC-5** Report PDF is generated and includes all required sections.

---

# PART E - SYSTEM ARCHITECTURE AND DATA DESIGN

## E.1 Logical Architecture

```text
[Browser: React SPA]
        | HTTPS (REST/JSON, multipart upload)
        v
[Nginx reverse proxy + TLS]
        v
[FastAPI service] ----------------------+
  | \_ Evidence API   \_ Custody API    |
  | \_ Analysis API   \_ Report API     |
  v                                     v
[PostgreSQL] <---- results/log ---- [Celery workers]
 ^ (append-only audit table)         | M2 Metadata (ffprobe)
 |                                   | M3 Temporal (OpenCV)
[Evidence store: read-only/MinIO WORM] | M4 CNN (PyTorch)
                                     | M5 Fusion, M8 Report
[Redis: queue] <---------------------+
[Signing key: env secret / KMS]   [Model registry: versioned weights]
```

## E.2 Analysis Pipeline (per evidence item)

```text
Upload -> Hash -> Store(RO) -> Log
                         \
Analyse job:
  1) ffprobe metadata + packet table (M2)
  2) decode frames -> feature signals:
       frame diff, optical flow, pHash, SSIM (M3)
  3) temporal detectors (gaps, dupes, jumps, GOP, OCR clock)
  4) patch/frame extraction -> CNN inference + Grad-CAM (M4)
  5) fusion -> per-second score -> events (M5)
  6) persist results + log ANALYSIS_COMPLETED (M6)
  7) on demand: PDF report (M8)
```

## E.3 Database Design (PostgreSQL)

**TABLE evidence**
`id UUID PK | case_id TEXT | original_filename TEXT | stored_path TEXT | size_bytes BIGINT | mime_type TEXT | sha256 CHAR(64) | sha512 CHAR(128) | uploaded_at TIMESTAMPTZ | uploaded_by TEXT | client_ip INET | user_agent TEXT | status TEXT`

**TABLE video_metadata**
`evidence_id FK | container TEXT | codec TEXT | width INT | height INT | fps NUMERIC | duration_s NUMERIC | bitrate BIGINT | creation_time TEXT | encoder TEXT | raw_ffprobe JSONB`

**TABLE analysis_run**
`id UUID PK | evidence_id FK | started_at | finished_at | status | pipeline_version TEXT | model_name TEXT | model_version TEXT | model_sha256 CHAR(64) | params JSONB | overall_verdict TEXT | overall_score NUMERIC`

**TABLE finding**
`id UUID PK | run_id FK | detector TEXT | type TEXT | start_s NUMERIC | end_s NUMERIC | start_frame INT | end_frame INT | confidence NUMERIC | severity TEXT | explanation TEXT | artifacts JSONB (paths to thumbnails/heatmaps)`

**TABLE window_score**
`run_id FK | second INT | score NUMERIC | components JSONB`

**TABLE custody_log (APPEND-ONLY)**
`seq BIGSERIAL PK | entry_id UUID | evidence_id UUID NULL | action TEXT | operator TEXT | case_id TEXT | ts_utc TIMESTAMPTZ | client_ip INET | user_agent TEXT | details JSONB | prev_hash CHAR(64) | entry_hash CHAR(64) | signature BYTEA | key_id TEXT`

- Triggers: BEFORE UPDATE / DELETE / TRUNCATE -> RAISE EXCEPTION.
- App DB role has INSERT + SELECT only on this table.

**TABLE log_checkpoint**
`id | seq_upto | head_hash | created_at | signature | tsa_token (optional)`

**TABLE report**
`id UUID | run_id FK | path | sha256 | generated_at`

## E.4 Hash-chain algorithm (pseudo-code)

```text
canonical = RFC8785_canonical_json({entry_id, evidence_id, action,
              operator, case_id, ts_utc, client_ip, user_agent, details,
              seq})
entry_hash = SHA256( bytes.fromhex(prev_hash) || canonical )
signature  = Ed25519_sign(private_key, bytes.fromhex(entry_hash))
INSERT row inside a serialisable transaction using
`SELECT ... FOR UPDATE` on the chain head (or a single-writer advisory
lock) so two concurrent requests cannot fork the chain.

VERIFY: iterate seq=1..N; recompute canonical + entry_hash; compare to
stored; check prev_hash linkage; verify signature with public key;
report first failure.
```

## E.5 REST API (OpenAPI 3.1): main endpoints

| Method and path | Purpose |
|---|---|
| `POST /api/v1/evidence` | upload (multipart) -> receipt |
| `GET /api/v1/evidence` | list |
| `GET /api/v1/evidence/{id}` | details + latest result |
| `GET /api/v1/evidence/{id}/stream` | video stream (range requests, logged) |
| `POST /api/v1/evidence/{id}/verify` | re-hash and compare |
| `POST /api/v1/verify/compare` | upload suspect copy, compare hash |
| `POST /api/v1/evidence/{id}/analyse` | queue analysis -> job id |
| `GET /api/v1/jobs/{job_id}` | progress/status |
| `GET /api/v1/evidence/{id}/results` | findings + timeline scores |
| `GET /api/v1/evidence/{id}/frames/{n}` | frame/heatmap image |
| `GET /api/v1/evidence/{id}/custody` | custody log entries |
| `POST /api/v1/custody/verify` | verify full chain |
| `GET /api/v1/custody/export?evidence_id=` | JSON export |
| `POST /api/v1/evidence/{id}/report` | generate PDF |
| `GET /api/v1/reports/{id}` | download PDF |
| `GET /api/v1/health`, `/version`, `/model` | admin |

## E.6 UI Screens (single site, sections/tabs)

1. Upload (operator, case ID, dropzone, receipt card with hash)
2. Evidence list (status chips, hash short form)
3. Evidence detail: player + suspicion timeline + findings table + frame compare + "Verify integrity" + "Generate report"
4. Custody log (table, chain-status badge, Verify chain, Export)
5. Compare suspect copy

---

# PART F - MODULE-BY-MODULE BUILD DOCUMENTS

Each module: Objective | Inputs | Outputs | Steps to build | Libraries | Key algorithms | Configuration | Tests | Definition of Done (DoD).

## M0 - PROJECT FOUNDATION (do first)

**Objective:** repo, environment, CI, skeleton so every later module drops in.

**Steps:**

1. Create Git repo; branch model: main (protected) + feature/*; Conventional Commits; PR template; CODEOWNERS (even if solo).
2. Create folder structure (Part L).
3. Docker Compose: api, worker, db, redis, web, minio (optional).
4. pyproject.toml (Poetry/uv), pinned dependencies; package.json for web.
5. Config via environment variables (pydantic-settings); `.env.example`.
6. Logging (structlog JSON), error-handling middleware, request-ID.
7. Alembic init; first migration with all tables from E.3.
8. CI pipeline: ruff, black --check, mypy, pytest, eslint, build, bandit, pip-audit, trivy.
9. pre-commit hooks.

**DoD:** `docker compose up` brings up empty system; /health returns OK; CI green.

## M1 - EVIDENCE INGESTION AND HASHING

**Objective:** secure upload, SHA-256, read-only storage, receipt.
**Inputs:** video file, operator, case ID.
**Outputs:** evidence row, stored file, receipt, log entries.

**Steps:**

1. Endpoint POST /evidence using streaming (read in 1-8 MB chunks).
2. While streaming to a temp file, update hashlib.sha256() (and sha512).
3. After upload: validate magic bytes (python-magic) + `ffprobe` can open it + has a video stream + duration > 0.
4. Move temp file -> evidence/<yyyy>/<mm>/<uuid>.<ext> (atomic rename), set file mode 0444, directory owned by a non-writable path for the API user where possible (or store in MinIO with object-lock).
5. Re-read stored file and recompute SHA-256 (write verification). Mismatch => delete temp, fail, log FAILED_ACTION.
6. Insert evidence row; write custody entries UPLOAD and HASH_VERIFIED in same DB transaction logic (if log write fails, roll back).
7. Return receipt JSON (id, sha256, size, timestamp).
8. Duplicate detection by sha256 unique index (warn + log).

**Security:** enforce max size; sanitise names; never trust Content-Type; never execute uploaded content; run ffprobe with `-nostdin`, timeout, no shell.

**Tests:** known-vector hash tests (empty file, "abc"); 1 GB streaming memory test (RSS stays flat); byte-flip test; wrong extension test; zero-byte file; corrupt video; duplicate upload.

**DoD:** AC-1 and AC-2 pass.

## M2 - METADATA AND CONTAINER FORENSICS

**Objective:** extract technical metadata and flag editing traces.

**Steps:**

1. Run: `ffprobe -v quiet -print_format json -show_format -show_streams`
2. Run: `ffprobe -select_streams v:0 -show_entries packet=pts_time,dts_time,duration_time,size,flags -of json` (packets) and frame-level: `-show_frames` (pict_type, key_frame, pkt_pts_time).
3. Parse into dataclasses; store raw JSON in DB.
4. Rule engine (each rule -> Finding with severity + explanation):
   - **R1** Encoder/handler string matches editing tools or generic libx264/Lavf when the declared camera brand differs.
   - **R2** Missing creation_time or tags stripped.
   - **R3** Container duration vs sum of packet durations mismatch > tolerance.
   - **R4** Declared constant fps but packet interval variance too high (VFR).
   - **R5** Non-standard time_base/edit lists.
   - **R6** Codec/resolution/fps differs from supplied camera profile (optional).
5. Keep rules in a YAML/JSON config so they can be tuned/extended.

**Note:** metadata is easy to forge/strip. Treat as weak-to-medium evidence.

**Tests:** golden files (original camera clip vs ffmpeg re-encoded clip vs metadata-stripped clip).

**DoD:** rules fire correctly on the golden set; < 5% false alarms on clean clips.

## M3 - TEMPORAL INTEGRITY ANALYSIS (deleted / duplicated / inserted frames)

**Objective:** timestamp and visual-continuity forensics.

**Signals computed per frame t** (OpenCV, grayscale, resized to e.g. 320x180 for speed, but PTS from original):

- `s1(t)` = mean absolute difference between frame t and t-1
- `s2(t)` = SSIM(t, t-1) (or 1-SSIM)
- `s3(t)` = optical-flow magnitude (Farneback) mean
- `s4(t)` = perceptual hash Hamming distance (dHash) t vs t-1
- `s5(t)` = PTS interval dt(t) = pts(t) - pts(t-1)

**Detectors:**

- **D1 Timestamp gap:** dt(t) > k * median(dt), k=1.5 (config). Estimated deleted frames = round(dt/median) - 1. Strong indicator when timestamps were not rewritten.
- **D2 Duplicate/frozen frames:** s1 ~ 0 and s4 = 0 for >= n consecutive frames (distinguish from static scenes: compare against the camera's natural sensor noise floor; true consecutive CCTV frames rarely have exactly identical pixels unless duplicated/paused).
- **D3 Visual discontinuity (cut):** robust z-score z = 0.6745*(s - median)/MAD; flag where z > 6 (config) AND not explained by lighting/auto-exposure change (check histogram shift). Cross-check with D1; if no PTS gap but strong visual jump => video may have been re-timestamped after deletion.
- **D4 GOP analysis:** list I-frame positions; compute spacing; CCTV encoders normally use fixed GOP. Irregular spacing, a lone extra I-frame or GOP length change at a point suggests cut/re-encode at that point.
- **D5 Burned-in clock OCR (if overlay exists):** crop ROI (user-selectable or auto-detected by Tesseract/PaddleOCR), sample 1 frame/sec, parse datetime, check expected +1 s progression; flag jumps/backwards/repeats. Great for CCTV.
- **D6 Frame insertion/reorder:** check that frame t is closer to t-1 than to any frame t+k and vice versa; sequence-consistency via flow forward-backward error.

**Implementation notes:**

- Stream frames; never hold the whole video in memory.
- Use multiprocessing per chunk with overlap of 1 frame.
- Cache signals in .npy for reuse and for the temporal CNN.

**Output:** list of Findings (type: TIMESTAMP_GAP, DUPLICATE_FRAMES, VISUAL_CUT, GOP_IRREGULAR, CLOCK_JUMP, ...), with times and frame numbers.

**Tests:** synthetic ground truth: delete N frames at known positions (with and without timestamp rewrite), duplicate segments, insert foreign segment. Measure detection rate and localisation error (frames/seconds).

**DoD:** meets H.6 temporal targets.

## M4 - CNN-BASED VISUAL TAMPER DETECTION (Deep Learning)

**Objective:** detect spatial/visual manipulation inside frames (copy-move, splicing/object insertion, object removal/inpainting, re-compression traces) and temporal discontinuity patterns.

### Model A: Spatial Tamper CNN

- **Input:** 128x128 or 224x224 RGB patch + optional high-pass noise residual channels (SRM filters or simple Laplacian). Forensic CNNs perform much better on noise residuals than raw RGB.
- **Backbone:** ResNet-18 or EfficientNet-B0 pretrained (ImageNet), modify first conv if using extra residual channels; head: 2-class (authentic/tampered) with dropout. Alternative baseline: small custom 5-block CNN for comparison in report (good for academic ablation).
- **Loss:** cross-entropy (class weights) or focal loss.
- **Training:** AdamW, lr 1e-4 (backbone) / 1e-3 (head), cosine schedule, batch 64, 20-40 epochs, early stopping on validation F1, mixed precision.
- **Augmentation:** horizontal flip, small crops, brightness/contrast, Gaussian noise, and *re-compression augmentation* (JPEG/H.264 CRF 18-35). This is critical because CCTV is always compressed. Do NOT use augmentations that destroy forensic traces (heavy blur/resizing) unless also applied equally to both classes.
- **Inference:** sliding patches over sampled frames (e.g., every 5th frame or every I-frame), average top-k patch probabilities per frame, per second.
- **Explainability:** Grad-CAM heatmap overlay on top-N frames.

### Model B: Temporal Discontinuity 1D-CNN (optional but recommended)

- **Input:** window of 64 consecutive frames of feature vectors [s1, s2, s3, s4, s5, GOP flag]; **output:** probability that a cut/insertion occurs inside the window plus center position (regression or per-step sigmoid).
- Train on features from synthetic videos (cheap; no images needed).

**Steps:**

1. Build data (Part G).
2. Write Dataset/DataLoader (split by VIDEO ID).
3. Train baseline; log in MLflow.
4. Hyper-parameter search (small).
5. Calibrate probabilities (temperature scaling / Platt) on validation.
6. Export TorchScript/ONNX; store SHA-256 of weights; model card (training data, metrics, limitations).
7. Inference service wrapper with batch size and device auto-detect.

**Tests:** unit test for I/O shapes, determinism with fixed seed, regression test on 10 golden frames, performance benchmark.

**DoD:** meets H.6 CNN targets on held-out test videos.

## M5 - FUSION, SCORING AND TIMELINE

**Objective:** combine all evidence into understandable results.

**Method (start simple, document it):**

```text
score(sec) = clip( w_t * temporal(sec) + w_c * cnn(sec) + w_m * meta, 0, 1)
defaults: w_t=0.45, w_c=0.40, w_m=0.15 (tune on validation set;
alternative: train logistic regression/gradient boosting on detector outputs).
```

**Corroboration rule:** raise confidence when >= 2 independent detectors flag the same 2-second neighbourhood; lower when only a weak metadata rule fires.

**Steps:**

1. Normalise each detector output to 0-1 per second.
2. Weighted fusion + corroboration bonus.
3. Threshold to Low/Medium/High (config).
4. Merge adjacent windows -> Events; generate plain-language explanation strings from templates (e.g., "Timestamp gap of 0.84 s (approx. 21 missing frames) at 00:03:12.40; visual discontinuity also detected").
5. Persist window_score + finding rows.

**Tests:** unit tests with fabricated detector outputs; monotonicity tests.

**DoD:** results page shows timeline and events; thresholds configurable.

## M6 - TAMPER-EVIDENT CHAIN OF CUSTODY

**Objective:** the audit log (E.3/E.4).

**Steps:**

1. Generate Ed25519 keypair offline; private key into secret store/env file (permissions 600); public key committed/exported (for third-party verify).
2. Implement `CustodyService.append(action, evidence_id, operator, case_id, request_ctx, details)` with locking so the chain never forks.
3. DB hardening: separate DB role (INSERT/SELECT only), BEFORE UPDATE/DELETE/TRUNCATE triggers, revoke privileges.
4. Middleware: automatically logs VIEW/DOWNLOAD for evidence endpoints.
5. `verify_chain()`: recompute and report; expose via API/UI.
6. Checkpoints: scheduled job (daily) creates signed head-hash file; offer download; optional RFC 3161 timestamp request to a free TSA.
7. Export: JSON (all fields) + PDF; ship `verify_log.py` standalone script and public key so verification works offline without the app.
8. Failure policy: if the log cannot be written, the action must fail (fail-closed).

**Tests:** tamper tests (edit a field, delete a row, reorder rows, replace signature, swap whole DB) -> verifier must flag each; concurrency test with 100 parallel appends -> single linear chain.

**DoD:** AC-3 passes.

## M7 - VERIFICATION SERVICE

**Steps:**

1. `verify_evidence(id)`: stream-hash stored file, compare with DB sha256; also compare with the hash recorded in the UPLOAD log entry (double check: catches DB-row tampering).
2. `compare_suspect(file)`: stream-hash the uploaded suspect file (do not store unless user asks), compare with originals, report identical / different; if different, optionally offer to run analysis on it as a new evidence.
3. Log every verification; background scheduled re-verification job.

**DoD:** correct MATCH/MISMATCH in all test cases, all logged.

## M8 - FORENSIC REPORT GENERATOR

**Contents (in this order):**

1. Cover (case, evidence ID, report ID, date, operator)
2. Evidence identification (filename, size, SHA-256 / SHA-512, algorithm)
3. Methodology and tool versions (FFmpeg, OpenCV, PyTorch, model hash)
4. Metadata findings
5. Temporal findings
6. CNN findings (+heatmaps)
7. Suspicion timeline chart and event table
8. Custody log summary + chain verification status
9. Conclusion (indicator language only)
10. Limitations
11. Report hash

**Steps:** Jinja2 HTML -> PDF (WeasyPrint/ReportLab); embed charts as images (matplotlib); compute SHA-256 of PDF; log REPORT_GENERATED.

**DoD:** AC-5 passes; report reproducible (same inputs -> same content).

## M9 - WEB FRONTEND (single website)

**Steps:**

1. Wireframes (Figma/paper) for the 5 screens in E.6.
2. Set up Vite + React + TS + Tailwind; API client generated from OpenAPI (openapi-typescript).
3. Build Upload (progress, receipt), Evidence list, Detail page.
4. Timeline component: Recharts area chart; click -> player.currentTime.
5. Findings table with severity badges and explanation text.
6. Custody log table with "Verify chain" button and status badge.
7. Accessibility, error states, loading skeletons, responsive layout.
8. Playwright E2E: upload -> analyse -> view -> verify -> report.

**DoD:** all UC-01..UC-06 work end to end from the browser.

## M10 - BACKGROUND JOBS AND PIPELINE ORCHESTRATION

**Steps:** Celery tasks per stage (metadata, temporal, cnn, fusion), a chord/chain that reports progress %; task timeouts; retries with backoff; idempotent writes (delete-and-replace results for the run ID); GPU worker concurrency = 1; resource limits in Compose. Progress stored in Redis and exposed by /jobs/{id}.

**DoD:** killing a worker mid-job does not corrupt data; job resumes/fails cleanly and is logged.

## M11 - SECURITY HARDENING

**Checklist:** TLS; security headers; CORS allow-list; rate limiting (slowapi); upload limits; safe subprocess usage; path traversal protection (never use user-supplied paths); secrets management; dependency scanning; container running as non-root; read-only root filesystem where possible; DB least privilege; backups; log redaction; OWASP ASVS L1 checklist ticked in docs.

## M12 - DEPLOYMENT, MONITORING, DOCUMENTATION

**Steps:** production Compose/Kubernetes manifests (Compose is enough for a project); Nginx + TLS; backup scripts; health checks; Prometheus metrics (jobs/min, failures, queue length); README, INSTALL, USER_GUIDE, ADMIN_GUIDE, API docs, model card, dataset datasheet, this SRS, test report, demo video/script.

---

# PART G - DATASET PLAN

## G.1 Reality check

There is no single perfect public "CCTV tampering" dataset that fits every detector. The industry-standard approach is therefore:

- (a) gather real, clean surveillance-style videos (authentic class),
- (b) CREATE tampered versions yourself with scripted, reproducible manipulations (automatic, exact ground-truth labels),
- (c) add any public forgery datasets for external validation.

Always check each dataset's current availability and licence before use, and cite them in the report.

## G.2 Sources of AUTHENTIC (clean) video

**Public surveillance / CCTV-style data (research use; verify licences):**

- VIRAT Video Dataset (surveillance, outdoor)
- UCF-Crime (real CCTV clips; large; use normal videos as clean sources)
- CUHK Avenue and UCSD Pedestrian (small, fixed-camera scenes)
- MOT Challenge / PETS / i-LIDS style fixed-camera sets
- DAVIS and YouTube-VOS (high-quality videos with object masks, very useful for creating inpainting/object-removal and object-insertion forgeries with real masks)

**Your own footage (best for realism, zero licence issue):**

- Record with phone/webcam/IP-camera (e.g., any RTSP camera, or a cheap Wi-Fi CCTV camera) at different places, times of day, lighting. Record in the camera's native H.264/H.265 format so compression traces are genuine CCTV-like. Obtain consent; avoid identifiable private persons; blur or avoid faces if sharing the dataset.

**Existing video-forgery research datasets** (use mainly for TESTING/benchmark; verify availability): SULFA (copy-move/inter-frame forgeries), REWIND (copy-move), VTD - Video Tampering Dataset (copy-move, swapping, splicing frames), GRIP video inpainting forensics sets. If any is unavailable, your synthetic set still stands alone.

## G.3 HOW TO CREATE TAMPERED DATA (script it: "tamper factory")

Use Python + FFmpeg + OpenCV with a fixed random seed and save a JSON label file per video (type, start_frame, end_frame, parameters).

| ID | Tamper | Description |
|---|---|---|
| T1 | Frame deletion | Remove N frames (N in {5,10,25,50,100,250}) at a random point; variants (a) keep original timestamps, (b) rewrite/regularise timestamps. |
| T2 | Frame duplication | Repeat a frame/short segment (replay or freeze). |
| T3 | Frame insertion | Insert a segment from another video of the same camera/scene or different scene. |
| T4 | Frame reordering/swap | Swap two segments. |
| T5 | Copy-move (spatial) | Copy an object region from one place/frame and paste in the same video (with feathered edges). |
| T6 | Splicing / object insertion | Paste an object from another video using DAVIS/YouTube-VOS masks. |
| T7 | Object removal / inpainting | Remove an object using classical inpainting (cv2.inpaint TELEA/NS) and, optionally, a learned video inpainting model for harder cases. |
| T8 | Speed manipulation | Drop every k-th frame / retime a segment. |
| T9 | Post-processing | After ANY edit, re-encode with the typical CCTV settings (H.264, CRF 20-32, various GOP sizes, bitrates) so the model learns compression-robust clues instead of "was re-encoded" shortcuts. |

**IMPORTANT (avoid shortcut learning):** re-encode the AUTHENTIC videos too using the same pipeline (same codec/CRF/GOP), otherwise the CNN will just learn "re-encoded vs original" instead of "tampered vs untampered". Provide "hard negatives": clean videos with legitimate lighting change, camera shake, static scenes, scene with people suddenly entering.

## G.4 MINIMUM DATASET SIZES (practical guidance)

Unit definitions: a "clip" = 10-60 s video, 720p-1080p, 15-30 fps. CNN samples are patches/frames extracted from clips.

**TIER 1: MINIMUM VIABLE (demo / viva-ready, transfer learning)**

- Clean source clips: >= 60 (>= 3 scenes/cameras, day + night)
- Tampered clips: >= 300 (>= 40 per major type T1-T7)
- Total hours: roughly 3-5 hours
- CNN training samples: >= 20,000 patches/frames per class (authentic vs tampered), derived from the clips; fine-tuning a pretrained ResNet-18/EfficientNet-B0
- Temporal model samples: >= 5,000 windows per class
- Test set (never touched): >= 40 clean + >= 80 tampered clips, ideally from scenes/cameras not used in training

**TIER 2: RECOMMENDED (credible final-year / publication-style results)**

- Clean clips >= 200 (>= 8 scenes/cameras); tampered >= 1,500
- >= 100,000 patches per class; multiple codecs/CRF/GOP/resolutions
- Test set >= 100 clean + >= 300 tampered, plus 1 external public dataset

**TIER 3: ROBUST / PRODUCTION-LEANING**

- Clean >= 500+, tampered >= 5,000+, many camera brands, bitrates, night/IR footage, H.265, different resolutions; formal cross-dataset evaluation.

**Rule of thumb:** training from scratch needs roughly 5-10x more data than fine-tuning; always prefer transfer learning with small data.

**Class balance target:** 50/50 in training (or use class weights); report the real-world imbalance separately in testing (most real videos are clean, so false-positive rate matters a lot).

## G.5 SPLITTING RULES (prevents inflated accuracy)

- Split by SOURCE VIDEO (and ideally by camera/scene), never by frame/patch.
- Train 70% / Validation 15% / Test 15% minimum; Tier 2+ keep one whole scene/camera for the test only.
- All tampered versions of a clean source video go into the SAME split.
- Freeze the test set at the start; touch it once for final numbers.

## G.6 LABELLING

- Auto-labels from the tamper factory (video-level, segment-level with start/end frames, and pixel mask for T5-T7).
- Store labels as JSON/CSV + masks as PNG; keep a manifest with SHA-256 of every dataset file (so the dataset itself is integrity-checked).
- Spot-check 5% manually (CVAT or simple notebook viewer) for label errors.
- Optional: CVAT for human labelling of real-world tampered samples.

## G.7 DATA ENGINEERING

- Folder layout: `data/raw/clean`, `data/raw/external`, `data/processed/clips`, `data/labels`, `data/patches`, `data/splits` (train/val/test lists).
- Version with DVC; keep a DATASHEET.md (source, licence, consent, size, processing, known biases).
- Generate patches lazily with a PyTorch Dataset to save disk.
- Storage estimate (Tier 1): ~10-30 GB; Tier 2: ~100-300 GB.

## G.8 ETHICS AND LEGAL FOR DATA

- Only use data you recorded with consent or that is licensed for research.
- Do not scrape private CCTV feeds or YouTube without checking terms.
- Keep personal data out of the repo; document anonymisation (face blurring) if sharing.

---

# PART H - MODEL TRAINING AND EVALUATION PLAN

## H.1 Experiments to run (document each in MLflow)

- **E1** Baseline custom CNN on RGB
- **E2** ResNet-18 on RGB
- **E3** ResNet-18 on RGB + noise residual
- **E4** EfficientNet-B0 on residual
- **E5** Add compression augmentation
- **E6** Temporal 1D-CNN vs rule-based
- **E7** Fusion weights vs learned fusion

(Ablation = marks in evaluation.)

## H.2 Metrics

- **Patch/frame level:** Accuracy, Precision, Recall, F1, ROC-AUC, PR-AUC, confusion matrix.
- **Video level:** TPR at fixed FPR (e.g., 5%), false-alarm rate on clean videos.
- **Localisation:** temporal IoU between predicted event and ground-truth segment; mean absolute timestamp error (seconds); deleted-frame count error.
- **Spatial (T5-T7):** pixel F1/IoU of heatmap vs mask (optional).
- **Robustness:** metrics vs CRF (18-35), resolution, noise, night footage.

## H.3 Calibration

Reliability diagram, ECE; calibrate before thresholding.

## H.4 Error analysis

List top false positives/negatives; show frames.

## H.5 Reproducibility

Fixed seeds, saved configs, environment lock, model card.

## H.6 TARGET ACCEPTANCE (realistic for Tier 1-2; adjust after baseline)

- Timestamp-gap / frame-deletion detection (T1, timestamps preserved): >= 95% recall, localisation within +/- 0.5 s.
- Frame deletion with rewritten timestamps (visual-only): >= 80% recall.
- Duplicate frames (T2): >= 95% recall.
- CNN spatial forgery (T5-T7) frame-level: ROC-AUC >= 0.90, F1 >= 0.85 on the held-out test split (expect lower on unseen cameras; report it).
- False alarms on clean test videos: <= 5% at video level (High severity).

State clearly that results are on your dataset and may not generalise.

---

# PART I - TESTING STRATEGY

| Level | What | Tools |
|---|---|---|
| Unit | hash, chain, detectors, rules, fusion | pytest, hypothesis |
| Integration | API + DB + queue + FFmpeg | pytest, testcontainers |
| ML tests | shape, determinism, golden frames | pytest |
| End-to-end | UI flows UC-01..06 | Playwright |
| Security | SAST, deps, container, fuzz upload | Bandit, pip-audit, Trivy, ZAP baseline |
| Performance | big files, concurrency | Locust/k6 |
| Forensic validity | tamper tests on log, file, DB | custom scripts |
| Usability | 3-5 users complete tasks | checklist + feedback |

## Key test cases (sample)

- **TC-01** Upload valid MP4 -> SHA-256 equals `sha256sum`.
- **TC-02** Upload .txt renamed .mp4 -> rejected, logged.
- **TC-03** Flip 1 byte in stored file -> verify = MISMATCH + logged.
- **TC-04** Modify a log row directly in DB -> chain verify names that seq.
- **TC-05** Delete a log row -> verify detects gap/link break.
- **TC-06** 100 parallel uploads -> chain linear, no duplicates.
- **TC-07** Video with 50 frames deleted (timestamps kept) -> TIMESTAMP_GAP event within 0.5 s of truth.
- **TC-08** Clean video re-encoded -> no High events (false-positive control).
- **TC-09** Copy-move video -> CNN flags region; Grad-CAM overlaps mask.
- **TC-10** Kill worker mid-analysis -> status failed/retry, evidence untouched.
- **TC-11** Report PDF contains hashes, model hash, limitations statement.
- **TC-12** Malicious filename `../../etc/passwd` -> safely stored by UUID.

**Entry/Exit:** all Must requirements have >= 1 passing test; critical/high defects = 0 at release; coverage >= 80% on core modules.

---

# PART J - SECURITY, PRIVACY AND LEGAL NOTES

- Threat model (STRIDE) one-pager: tampering with evidence file (mitigated by RO storage + hash), tampering with DB/log (hash chain + signatures + checkpoints), repudiation (log + signatures), info disclosure (TLS, no public listing of evidence), DoS (rate limit, size limit), elevation (non-root containers, least-privilege DB).
- Because there is no authentication (by requirement), the system must be deployed on a trusted/internal network or behind network-level access control (VPN/IP allow-list/reverse-proxy basic auth). Document this.
- Self-declared operator names are not identity proof; state it.
- CCTV footage can contain personal data: store only what is needed, secure backups, consider the DPDP Act, 2023.
- The tool supports an expert's work; courts consider qualified expert testimony. Do not market it as automatic legal proof.

---

# PART K - BUILD ROADMAP ("ONE BY ONE")

Assumes ~16 weeks, 1-3 developers. Compress/extend as needed. Each phase ends with a demo + tag (v0.x) and updated docs.

- **PHASE 0 (Week 1): Planning**
  - Finalise this SRS; create repo, board (GitHub Projects/Jira), CI skeleton.
  - Install tools: Python 3.11, Node 20+, Docker, FFmpeg, PostgreSQL, Redis. (See Appendix 1 for the versions actually adopted.)
  - Start recording/collecting clean video NOW (long lead time).
- **PHASE 1 (Weeks 2-3): Foundation + Evidence Integrity [M0, M1, M7-part]**
  - Compose stack, DB migrations, upload + streaming SHA-256, RO storage, receipt API, minimal UI upload page.
  - Milestone v0.1: upload -> hash -> verify works (AC-1, AC-2).
- **PHASE 2 (Weeks 3-4): Chain of Custody [M6]**
  - Hash chain, signatures, DB triggers, verify-chain, export, verifier script.
  - Milestone v0.2: AC-3 passes; tamper demo ready (great for viva).
- **PHASE 3 (Weeks 4-6): Metadata + Temporal Analysis [M2, M3]**
  - ffprobe parsing, rule engine; frame signals; D1-D6 detectors.
  - Build tamper factory scripts T1, T2, T3, T4, T8 (temporal tampers).
  - Milestone v0.3: results API + timeline UI for rule-based detectors.
- **PHASE 4 (Weeks 5-9): Dataset + CNN [M4, Part G/H]**
  - Finish tamper factory T5-T7, build manifests/splits, DVC.
  - Train baseline -> improved models, ablations, calibration.
  - Integrate inference + Grad-CAM; temporal 1D-CNN.
  - Milestone v0.4: model meets H.6 (or documented gap + plan).
- **PHASE 5 (Weeks 9-11): Fusion, Jobs, UI Polish [M5, M10, M9]**
  - Fusion + events; Celery pipeline with progress; full evidence-detail UI; frame compare viewer; suspect-copy compare.
  - Milestone v0.5: complete user flow UC-01..UC-05.
- **PHASE 6 (Weeks 11-12): Reporting [M8]**
  - PDF report, report hash, BSA-style certificate section.
  - Milestone v0.6: UC-06.
- **PHASE 7 (Weeks 12-14): Hardening and Testing [M11, Part I]**
  - Security checklist, performance/load tests, E2E tests, bug fixing, test report, threat model.
  - Milestone v0.9 (release candidate).
- **PHASE 8 (Weeks 14-16): Deploy, Document, Defend [M12]**
  - Production Compose, TLS, backup/restore drill, user/admin guides, model card, datasheet, demo video, final report, presentation.
  - Milestone v1.0.

**Definition of Done (every task):** code reviewed, tests written and passing, lint/type checks clean, docs updated, log/audit behaviour verified, merged via PR with green CI.

---

# PART L - REPOSITORY STRUCTURE AND ENGINEERING STANDARDS

```text
cctv-forensics/
|-- README.md  LICENSE  CHANGELOG.md  .env.example  docker-compose.yml
|-- docs/  srs.md  architecture.md  threat_model.md  user_guide.md
|          model_card.md  dataset_datasheet.md  test_report.md
|-- backend/
|   |-- app/
|   |   |-- main.py  config.py  deps.py
|   |   |-- api/v1/  evidence.py  analysis.py  custody.py  verify.py  report.py
|   |   |-- core/  hashing.py  signing.py  logging.py  security.py
|   |   |-- custody/  chain.py  service.py  verify_chain.py  checkpoint.py
|   |   |-- forensics/
|   |   |   |-- metadata/  ffprobe.py  rules.py
|   |   |   |-- temporal/  signals.py  gaps.py  duplicates.py  cuts.py  gop.py
|   |   |   |              clock_ocr.py
|   |   |   |-- cnn/  dataset.py  model.py  infer.py  gradcam.py
|   |   |   |-- fusion/  scoring.py  events.py
|   |   |   `-- base.py   (Detector interface: run(video)->List[Finding])
|   |   |-- reports/  builder.py  templates/
|   |   |-- workers/  celery_app.py  tasks.py
|   |   |-- models/  schemas/  db/   (SQLAlchemy, Pydantic, Alembic)
|   |-- tests/  (unit, integration, golden/)
|   `-- pyproject.toml
|-- ml/
|   |-- tamper_factory/  t1_delete.py ... t9_recode.py  manifest.py
|   |-- training/  train_spatial.py  train_temporal.py  eval.py  configs/
|   |-- notebooks/
|   `-- dvc.yaml
|-- frontend/  (src/components, pages, api, tests)
|-- tools/  verify_log.py   (standalone offline verifier)
|-- deploy/  nginx/  compose.prod.yml  backup.sh
`-- .github/workflows/ci.yml
```

## Engineering standards

- Code style: PEP 8 via Ruff/Black; type hints everywhere; docstrings.
- Detector plug-in interface so new detectors are added without touching the pipeline.
- Config over constants; no magic numbers in detector code.
- Every external command (ffmpeg/ffprobe) wrapped in one helper with timeout, argument list, stderr capture.
- Deterministic ML: seeds, versions pinned, weights hashed.
- Branching: trunk-based with short-lived feature branches; PR review; Semantic Versioning; signed tags for releases.
- Documentation as code, updated within the same PR as the change.

---

# PART M - RISKS, LIMITATIONS, HONEST CLAIMS

## Risks (and mitigation)

- **R1** Small/unrealistic dataset -> shortcut learning. Mitigate: re-encode both classes, split by video, hard negatives, external test data.
- **R2** High false positives on real CCTV (lighting, motion, compression). Mitigate: corroboration rule, calibrated thresholds, report as "indicators", test on hard negatives.
- **R3** Anti-forensic edits (timestamps rewritten, re-encoded after editing) reduce detectability. Mitigate: multiple detector families; state it.
- **R4** Compute limits for training. Mitigate: transfer learning, Colab/Kaggle, smaller patches, sample every Nth frame.
- **R5** Time overrun. Mitigate: prioritise Must items; CNN Model B, OCR, MinIO, RFC 3161, resumable upload are Should/Could.
- **R6** No authentication means anyone with network access can use it. Mitigate: network-level protection and documentation.
- **R7** DVR proprietary formats not decodable. Mitigate: document supported formats; ask vendor converter.

## Limitations to state in the report

- Hash verifies integrity only after upload, not authenticity before it.
- Detection is probabilistic, dataset-dependent, and not legal proof.
- Performance on unseen camera models/codecs may be lower than reported.
- Self-declared operator identity is not authenticated.
- A determined attacker with root access to the server and signing key could forge entries; checkpoints/timestamping and off-box key storage reduce (not eliminate) this risk.

---

# PART N - DELIVERABLES CHECKLIST AND TRACEABILITY

## N.1 Deliverables

- [ ] SRS (this document) + architecture + ER + sequence/use-case diagrams
- [ ] Source code (backend, frontend, ml, tools) with README
- [ ] Dockerised deployment
- [ ] Dataset (or generator scripts + manifest) + datasheet
- [ ] Trained models + model card + experiment logs
- [ ] Test plan, test cases, test report, coverage report
- [ ] Security checklist + threat model
- [ ] Sample forensic report (PDF) and exported custody log + verifier
- [ ] User guide, admin guide, API docs
- [ ] Demo video, final report, presentation

## N.2 Requirements Traceability Matrix (summary)

| Module | Requirements | Test cases | Phase |
|---|---|---|---|
| M1 | FR-ING-01..09 | TC-01, 02, 03, 06, 12 | 1 |
| M2 | FR-MET-01..04 | TC-08 | 3 |
| M3 | FR-TMP-01..07 | TC-07, 08 | 3 |
| M4 | FR-CNN-01..06 | TC-09 | 4 |
| M5 | FR-FUS-01..04 | TC-07, 08, 09 | 5 |
| M6 | FR-COC-01..08 | TC-04, 05, 06 | 2 |
| M7 | FR-VER-01..04 | TC-03 | 1, 5 |
| M8 | FR-REP-01..03 | TC-11 | 6 |
| M9 | FR-UI-01..05 | E2E suite | 1, 5 |
| M10 | NFR-REL, NFR-SCA | TC-10 | 5 |
| M11 | NFR-SEC-01..06 | TC-12 + scans | 7 |
| M12 | NFR-POR-01, docs | deploy drill | 8 |

## Immediate next steps (do these this week)

1. Install Python 3.11, Node 20, Docker, FFmpeg; create the Git repo. (See Appendix 1 for the versions actually adopted.)
2. Record or download your first 60 clean clips (Tier 1) in native H.264.
3. Build Phase 1: Compose stack + upload endpoint with streaming SHA-256.
4. Write the tamper-factory script for frame deletion (T1). It is quick and gives you ground truth for both the temporal detectors and the CNN.
5. Freeze the test split before any training begins.

**END OF DOCUMENT**

---

# APPENDIX 1 - REVISION NOTES (implementation decisions after the baseline)

These notes record decisions made while setting up the project (December 2026). Where a note differs from the text above, **this appendix takes precedence**. The owner should confirm or reject each item.

| # | Area | Baseline text | Adopted decision | Reason |
|---|---|---|---|---|
| 1 | Python | 3.11+ (C.1, K) | **3.13**, managed with uv | Current stable with broad library support. |
| 2 | Node.js | 20+ (K, steps) | **24 or newer** (26 LTS also works) | Node 20 reached end-of-life in April 2026. |
| 3 | PostgreSQL | 16 (C.6) | **18** | Current stable major. In the PostgreSQL 18 image the data volume mounts at `/var/lib/postgresql`. |
| 4 | Redis | unspecified version | **8.10** | Current stable line. |
| 5 | Docker | 24+ (D.2.4) | **Engine 29.x, Compose v5.x** | Docker 24 is long out of support. |
| 6 | FFmpeg | 6+ (C.3) | 6+ remains the minimum; developer machine runs **9.1** | FFmpeg is not in the containers until M1/M2; the container version will be chosen then. |
| 7 | Python lint/format | Ruff + Black + isort (C.8) | **Ruff (lint and format)** | Ruff covers all three. |
| 8 | Frontend lint | ESLint + Prettier (C.8) | **oxlint (Vite template default) + Prettier** | Template default; revisit if a rule is missing. |
| 9 | custody_log constraints | triggers + restricted role (E.3, FR-COC-05) | Adds **UNIQUE(prev_hash)** and **UNIQUE(entry_id)**, plus CHECK constraints on hash format | The database itself then prevents a forked chain. |
| 10 | log_checkpoint | not stated as append-only | **Append-only** (same triggers) | Checkpoints exist to detect tampering, so they must not be editable. |
| 11 | DB roles | "restricted DB role" (FR-COC-05) | Owner role runs migrations; **`forensics_app`** is the runtime role (SELECT/INSERT only on the log tables; no DELETE on evidence) | Least privilege (OWASP ASVS). |
| 12 | seq assignment (M6) | `seq BIGSERIAL` | Kept as identity column, but **CustodyService must set `seq = head.seq + 1` under lock** | A rolled-back insert burns a sequence value and would look like a gap. |
| 13 | Windows development | not covered | `.gitattributes` forces LF line endings; file-watch polling enabled for bind mounts | Avoids CRLF breaking shell scripts in containers and stale reloads. |
