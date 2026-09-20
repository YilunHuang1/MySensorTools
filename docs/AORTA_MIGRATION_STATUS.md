# Aorta migration execution record

Status: software migration and listed validation finished.
Physical acceptance limits remain explicit in the per-tool matrix.

Source baseline: vita-robot master `291b58055b54a924735604f26b840ab1f22b5427`
(2026-09-17). The final remote recheck advanced from `b405fb5d78` to `291b58055b`.
The single added commit changes EDU bridge packaging/access configuration; it does
not change the sensor messages, services or source paths used by these tools.
Source checkout is not modified. Aorta dependencies and deployed robot
versions must be recorded separately; a source revision is not deployment proof.

The tool repository is public. Private production implementations, robot captures,
credentials and customer logs are not copied into it. Readers use file-embedded
schemas and public file-format specifications. Synthetic tests are publishable.

## Delivery checklist

- [x] Shared MCAP reader: ROS CDR, Aorta BFBS, aliases, timestamps, errors (scope limits in the matrix)
- [x] Common log extraction and debug-case paths (scope limits in the matrix)
- [x] UWB offline conversion, truth/batch/vendor/plot workflows (scope limits in the matrix)
- [x] UWB online smoke, BLE/serial protocols and launch/deploy scripts (coverage and limits in the matrix)
- [x] LiDAR realtime, packet extraction, timing, PCD and Foxglove (scope limits in the matrix)
- [x] IMU MCAP, vibration, register tool build and protocol/argument review (coverage and limits in the matrix)
- [x] Camera capture, calibration, distortion, EEPROM and JSON helpers (coverage and limits in the matrix)
- [x] Infrared raw images and buildable QR bench (coverage and limits in the matrix)
- [x] Reference source/version metadata, documentation and packaged skills (scope limits in the matrix)
- [x] Per-entry clean-environment and real-data verification (scope limits in the matrix)
- [x] Dog 199 bounded live validation and evidence (coverage and limits in the matrix)
- [x] Final source/diff review and publication payload checks

GitHub synchronization is verified against the published commit in the delivery
message; this file records test evidence rather than a self-referential commit hash.

Existing IMU register changes are useful and retained for verification. The untracked
`lidar/realtime_check/Untitled` path note is left untouched and excluded from commits.

The user explicitly excludes `uwb/bench_control` from migration because that
bench still runs the old ROS system. Its script and README remain unchanged.

Online defaults are passive. Service restarts, pairing changes, direct sensor-register
writes and GPIO changes need a concrete controlled test and recovery procedure.

## Verified results (2026-09-17)

- 123 regression tests (including copied-folder workflows and two BLE logging checks) pass in a clean Python 3.12 environment: ROS CDR and synthetic BFBS decoding, aliases and
  ambiguity, bounded CLI parsing, missing-data reports, point fields and strides,
  image encodings, camera calibration models, serial framing/CRC/C5 extensions,
  and a real AprilTag detector with generated circle21h7 and blank frames.
- Serial fault tests cover corrupt CRCs/lengths, fragmented headers, malformed
  TLVs, short writes, disconnect cleanup and missing/rejected ranging setup ACKs.
  The current firmware's C5 34-byte declaration / 38-byte payload exception is
  handled only when its RSSI count proves the extension; an ordinary 34-byte C5
  followed by another TLV remains separate. Per the confirmed firmware convention,
  no standalone error-status report is normal (PASS); received errors retain
  their severity classification.
- Both MCAP derivative tools preserve original message order, empty registered
  channels, metadata and attachments in synthetic roundtrip tests. Non-finite
  point timestamps are rejected instead of silently changing scan boundaries.
- Dog 199 runs deployment `85ef4703b00afc3f090d08ef0fca7975a4581d62`, which is
  distinct from the master baseline. Passive UWB checks read Anchor 5.2.4,
  Tag 0.2.20, CONNECTED, battery 32%, and a successful empty current FaultMgr
  snapshot. No ranging frames were captured; the report correctly exits 2
  (INCOMPLETE), not PASS. A float-duration incompatibility found live was fixed.
- Stereo ISP capture: all eight requested topics produced decodable messages
  during a five-second sample. Full-mode live capture receives 14/17 streams;
  full NV12 left/right and right-half NV12 are missing, so the result is INCOMPLETE.
  Configured publisher names alone do not establish image production.
- LiDAR: a three-second raw stream demonstrates that serial packets span Aorta
  message boundaries. Reassembly recovers 8977 CRC-valid point packets versus
  8280 under the old per-message parser. One CRC failure/one sequence discontinuity
  remains in this sample; it is not attributed to hardware without more evidence.
  Three complete extracted scans contain 600 packets / 9600 points each, with no
  cross-frame timestamp regression in the two available scan boundaries.
  A later three-second live sample passes: 728 transport messages, 8995 point
  packets, 10 point clouds, zero CRC errors, sequence discontinuities and point
  timestamp regressions. The earlier anomalous recording remains recorded as such.
  PCD output now preserves arrival order instead of hiding regressions by sorting.
- IMU: real Aorta raw and LiDAR IMU decoded with their different source units;
  vibration CSV and plots generated. Preserved register-tool changes compile on
  S100 ARM64 without compiler warnings and `--help` works. No SPI/register writes have been tested.
- Infrared: the user confirmed it is normally disabled and authorized enabling it.
  Aorta enable and disable both returned SUCCESS. The bounded capture received
  25 mono8 1536x1160 frames plus 25 H.265 messages, at approximately 15 Hz with no
  timestamp regressions. All images exported; RAW/MCAP exports match pixel-for-pixel;
  H.265 decoded successfully. The detector processed all 25 images with zero
  target-ID-2 detections. Physical target/pose accuracy is not established by that
  scene. After restoring disabled state, a two-second recording received zero images.
- Raw captures, private logs and reports are under ignored `.validation/`, not
  public fixtures. No production service has been restarted or persistently reconfigured.
  Only the authorized temporary infrared enable/disable operation changed camera state.

## Additional completed workflows

- Clean root-package installation with analysis/device/infrared/test dependencies;
  43 CLI-help or shell-syntax checks passed. Python compilation and diff whitespace
  checks passed. Linux BLE dependencies and help validated in a new isolated 199
  directory, with no Bluetooth advertisement or serial device opened.
- UWB truth workflow processed 72 height-zero files out of 216 source files;
  batch workflow processed all 216 / 51354 records. Vendor comparison, source CSV
  recheck, serial charts, corrected-CSV PNG/GIF workflows completed.
- LiDAR preview MCAP preserves all 728 original message payloads, schemas and
  timestamps and adds three point clouds. Merge/downsample, PLY roundtrip and
  LAS quantization checked on 4310 points. Calibration table analysis and all
  three timestamp comparison modes executed.
- Full entry-by-entry coverage and limits are recorded in
  [TOOL_VALIDATION_MATRIX.md](TOOL_VALIDATION_MATRIX.md).

## Scope and remaining physical acceptance limits

- UWB bench stays on its original ROS implementation by explicit user request.
  There is no pending bench-interface decision. Historical and current online smoke
  modes only observe ranging; neither automatically starts it. A connected Tag
  with ranging disabled is not a migration failure or a passed ranging test.
- BLE radio/serial control and register-write operations were checked through
  protocol/error simulation, imports and device builds where applicable. Physical
  radio pairing and register-write/restoration acceptance have not been performed.
- Source compatibility is checked against the master baseline; 199's deployed
  revision is separately recorded. This does not assert that 199 runs that master.
- The matrix documents GUI and physical accuracy limits rather than claiming them
  as device acceptance. Public commits contain only tool code, synthetic fixtures
  and documentation; private capture files remain local.

## Single-directory deployment correction (2026-09-17)

The first migration mistakenly relied on a root-installed shared package and did
not cover the original copy-folder workflow. The intermediate bundle/private
installer added unnecessary steps and has been removed.

`uwb/smoke_test` now includes the six shared modules it uses. Copy that complete
folder, run `python3 -m pip install -r requirements.txt`, then run the existing
`python3 uwb_smoke_test.py --mode online --ranging-duration 15` command.
No root project install, archive builder, .deps directory or PYTHONPATH override
is required. Regression tests run the copied directory without site packages and
check that embedded modules match the shared source exercised by the test suite.
The user-facing missing-dependency message points to this normal install command.

Verified on 199 at `/app/uwb/smoke_test` after copying the folder and installing
`requirements.txt` with system Python 3.10.12. The directory contained no `.deps`,
`pyproject.toml` or installer. The unchanged 15-second online command completed:
Anchor 5.2.4, Tag 0.2.20, CONNECTED/32%, zero current faults; 4 PASS / 1 WARN /
1 SKIP, exit 2 because ranging is disabled. No service or ranging state changed.
The earlier deployment and reports were backed up before replacement.

## All-tool independent-folder correction (2026-09-17)

The repository is a collection of independently copied tools. The 22 Python tool
folders listed in [INDEPENDENT_TOOLS.md](INDEPENDENT_TOOLS.md) now carry their own
requirements and the minimal shared runtime modules they use. Local configuration,
LiDAR calibration, nested script imports, the truth-workflow installer and BLE
deployment helper no longer depend on the repository root. The packaged IMU skill
script is self-contained too. The legacy UWB bench remains byte-for-byte unchanged.

Validation: 123 tests passed. Each independent directory was copied into a temporary
location and run with Python site initialization disabled; dependency paths were
added explicitly, so an editable root installation could not mask missing files.
Tests check embedded-source consistency, entry points, seven synthetic data
workflows and the full online-smoke path with simulated Aorta executables and
five ranging samples at 20 Hz (PASS with an explicit 12 Hz threshold).

Real-data replays from copied directories exported 273 historical UWB messages,
parsed robot logs and IMU data, exported and processed 25 infrared frames, and
created three LiDAR preview clouds using the calibration inside the copied folder.
The independent LiDAR checker correctly returned FAIL on the previously anomalous
recording: one CRC failure, one sequence discontinuity and no pointcloud channel.
This is expected detection, not a new clean sensor sample.

Online zero-frame handling now checks state before and after capture: two CONNECTED
snapshots produce SKIP, two RANGING snapshots produce FAIL, and unknown/changing
states remain WARN. Any skipped acceptance remains INCOMPLETE. The original ROS
online check only subscribed with `ros2 topic hz /uwb/data`; it did not start ranging.
Earlier in this session, CONNECTED/BLE plus a timeout from the independent official
`aorta topic echo uwb/ranging --count 1` confirmed no ranging stream. The mechanism
that enabled ranging in the user's older successful session cannot be reconstructed.

The updated scripts were backed up and deployed to `/app/uwb/smoke_test` on 199.
The 14:30 live run completed with 5 WARN / 1 SKIP, exit 2: firmware schemas were
unavailable and state timed out. Read-only systemd inspection confirmed uwb.service
had stopped successfully at 14:20:57, before this deployment/test; the fault snapshot
also reported UWB link/signal timeouts. No service was started or stopped by this
correction. Thus the latest run verifies independent execution and unavailable-service
reporting, not physical ranging acceptance or live CONNECTED classification.

## Confirmed smoke acceptance criteria (2026-09-17)

The user confirmed a minimum online ranging rate of 18 Hz. It is now the default
for both CLI and checker, with an optional command-line override. The user's
313-frame, 20.84 Hz sample therefore meets this rate criterion. Standalone silence
on the error-status channel is normal for this firmware and now produces PASS;
reported critical/noncritical errors and independent heartbeat/CRC checks retain
their existing classification. This correction uses regression tests, including
17/18/20.84 Hz boundaries and copied-folder execution with no threshold argument;
33 focused tests passed; the physical Anchor reboot was not rerun.
The previous 199 deployment path `/app/uwb/smoke_test` no longer existed when
checking for a backup, so this correction was not copied to the device.

## Non-blocking old UWB timeout (2026-09-17)

An existing `0x40060102` from before the current capture no longer prevents PASS
when both current ranging rate and data integrity pass. This is a smoke-test
acceptance rule, not a claim that FaultMgr has restored the fault. Original fault
records remain in JSON alongside blocking/non-blocking classification and capture
start time. FaultMgr is never cleared or modified. New, undated, or other faults
and unsuccessful current samples retain the previous behavior.

43 focused tests passed, including copied-folder end-to-end online tests with and
without an old timeout, new/unknown timestamps, failed current sampling and mixed
faults.

Deployed the correction to the existing independent smoke folder on 199 after
backing up the changed files. At 14:55:08, a 15-second online test received 311
frames at 20.76 Hz; all six checks passed (exit 0). The existing old UWB timeout
remained in the report as non-blocking reference information. No service restart,
fault clearing, or ranging-control operation was performed. Device report:
`reports/smoke_test_report_20260917_145526.json`.


## IMU runtime tuning follow-up (2026-09-20)

The independently copied `imu/imu_reg_tools` folder now includes `imu_reg_tool`,
a client for the running SPI owner's tuning interface. It covers independent ODRs,
full scales, accel LPF2, gyro LPF1/HPF, readback and saved-configuration restore.
The old direct-SPI `imu_diag` remains an offline tool.

- Driver integration baseline: remote master `d58507ce79`, in a separate
  `vita-robot` worktree/branch. Private driver source is not copied here.
- 141 configuration/failure cases and copied-folder CLI/socket/save/restore tests
  pass on macOS and natively on 199 S100 (GCC 11, ARM64).
- The actual Imu/VQF code passes simulated-SPI integration under ASan/UBSan on
  Linux x86_64 and S100 ARM64: scaling, 50/100 Hz cadence, draining old samples
  before acknowledgement, rollback, and finite attitude.
- The ARM64 IMU library builds with the production Bazel target.
- 199's existing `locomotion.service` is unchanged (PID 17641 during validation).
  The deployed release is still `85ef4703b`; its runtime tuning endpoint is absent.
  **Real-chip online changes and walking comparison remain unverified.** Initial
  driver deployment requires compatibility checks and one service restart;
  subsequent tuning is designed to keep the service running.

See the folder README for commands, filter settling and the distinction between
chip ODR and driver/VQF cadence. These test results do not establish the cause of
walking drift or certify a parameter combination for walking.

## IMU startup configuration selected (2026-09-20)

The selected workflow is now a startup parameter file followed by a locomotion
restart for each experiment. The earlier runtime socket client is experimental
and is not required for this workflow. See `imu/imu_reg_tools/STARTUP_CONFIG_GUIDE.md`.

- The full ARM64 locomotion executable built successfully on kaifa in
  `ubuntu-dev-yilun`, using the exact 199 release source tree `85ef4703b` plus
  the IMU changes. No Mac Docker build was used.
- Configuration unit cases and actual Imu/VQF simulated-SPI integration passed
  ASan/UBSan on the development machine, including ignored writes/readback
  mismatch, scaling, sampling cadence and invalid configuration failures.
- The ARM64 configuration validator ran successfully on 199. This validator
  reads files only; it does not access SPI or apply parameters.
- Candidate locomotion SHA256:
  `0e8abd259b771d1c9bb32e4d26524c85cf905e663d7dce031d347df86ea8fdae`.
- Candidate staged under `/tmp/imu-startup-candidate-20260920` on 199; SHA256
  matches the development-machine artifact. The device dynamic loader resolved
  all required libraries with the service's library paths. The production binary
  remains unchanged (`13db8f4a1655a6bcc1e408f7975f5fd9531795edae1b49141a5def63123b6b0f`),
  and locomotion remained active with PID 825178 during this check.
- Following the operator's confirmation that 199 was lying down and stationary,
  the candidate was deployed and 13 hardware configurations passed register
  readback plus 200-frame static checks each (2600 frames). These cover independent
  52 Hz settings, 208/416 Hz, accel 2/8 g, gyro 125/1000 dps, LPF2 divisor 10,
  gyro LPF1 FTYPE 6, HPF 0.065 Hz, combined 833 Hz/16 g/4000 dps, and baseline restore.
- Original-binary rollback was exercised with another 200-frame check, followed
  by candidate reinstall and 200 final frames. Final defaults: 104 Hz, 4 g,
  250 dps, optional filters off. Final mean gravity magnitude was 1.013482 g;
  service active at 2026-09-20 17:51:08 CST, PID 1107287.
- Backup on 199: `/app_param/imu/backups/20260920-1745`. No walking command was
  sent; walking stability, calibrated angular-rate accuracy and full filter
  frequency response remain unverified. Physical coverage is the listed matrix,
  not every possible combination.
- Complete deployment guide and binary/tool attachments:
  https://vitadynamics.feishu.cn/docx/CcYGd4UhSoAgORxbHdxcy0i4nue
