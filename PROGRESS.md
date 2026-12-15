# Resolve progress

## 15 December 2026 (follow-up) — F4 crash fixed, structural cuts, mix-based targets

See DECISIONS.md for the reasoning. Commits on main: F4 crash fix (jit_guard), mix-based family targets (music_plan, Review section, acquisition targets), structural cut + seed-list ordering + 4 playlists, office PC prompt.

- F4 segfault: reproduced and fixed at the cause (corrupted shared Numba cache from concurrent writers). Regression test tests/test_jit_guard.py spawns concurrent cold starts then warm starts. No NUMBA_CACHE_DIR or OPENBLAS workaround needed any more.
- Still unproven until the office run: how many quiet songs actually get a replay vs structural cut, how good the structural cuts sound on real music, real library counts, and the 5 proof renders. NEEDS_MANAS.md has the single prompt; its report covers all of these.

## 15 December 2026 — Music gate and proof handoff

Reproduced standard reflective 0.27 → aggressive 0.94 on 84043fc before coding. DECISIONS.md records the diagnosis and alternatives. All active formats now check the selected song before encoding. The text planner reserves compatible distinct songs, and F1 checks its selected passage. Review shows both moods, energies, title and reason. A failed match leaves no song assignment, MP4 or performance attribution. Approved words, the 15-creator/20% gates and standard 20–25 seconds are unchanged.

Windows discovery retains the seven Spotify feeds, adds 18 named release searches on artist Topic channels, interleaves ranked genres and budgets accepted cuts by measured family. Local targets are ten per family. Weekly refresh splits its cap. The PC report records source and lookup results, download errors, selected cut, tag conflicts and shortfalls. Energy alone cannot verify a viral timestamp. A refreshed classifier can still misread emotion, and tempo/RMS can misread a half-time beat or heavily compressed master. Listen to the five cuts before approving.

**Live inventory and editorial proof remain pending.** This checkout has no production SQLite database, media, approved bank, discovery report or server credentials. Before and after counts by mood/energy are unknown. No media were acquired here. The old ten-track M0 probe and synthetic fixtures do not measure production. tools.music_audit snapshots old tags, remeasured cuts, usable tracks and approved-text disagreements. Energy bins are low below 0.40, medium 0.40–0.60 inclusive and high above 0.60. Follow the one prompt in NEEDS_MANAS.md for Windows acquisition and server --music-proof, which writes the five decisions beside the Review outputs.

Regression on Linux, Python 3.12.16. Full unittest discovery ran 128 tests in 124.95 seconds, 126 passed and two opt-in cases skipped. The separate ten-encode rotation run passed both cases. The six-output FFmpeg fixture and a separate five-slot mock proof exercised the render and manifest paths. An earlier run segfaulted during F4. The isolated office test, full suite and ten-encode run passed with fresh NUMBA_CACHE_DIR directories and OPENBLAS_NUM_THREADS=1. The optional browser test could not launch because the system Chromium binary was absent and the Playwright download was blocked. Review HTML assertions and dashboard HTTP tests passed. No Windows, live Gemini or real song results are claimed.

## 7 December review pass (Claude)

- F1 is speech captions only. The builder always renders it with no hook or extra lines, and the `--hook`/`--quote` overrides are gone.
- Removed AI and slogan text sources: `caption_bank.txt`, `poetic_bank.txt`, Gemini caption and poetic generation, and the published literary `quotes.jsonl`. On-screen text for P, L and F4 comes only from approved creator texts. `gemini_json` stays for passage, mood and ranking calls.
- F2 and F3 are retired and cannot be queued. Removed the Kokoro/Piper TTS engine, `tts_benchmark.py`, `render_baseline.py`, the Kokoro voice setting and the related .env keys. The format-weight slots stay so saved settings still load. Caption preset previews are kept.
- Removed the retired server probe runner (`tools/server_runner.sh`, `jobs/next_job.json`). `tools/m0_probe.py` stays because Windows acquisition imports it.
- The creator text bank is read from the checkout's `state/genre_quotes`, where the harvester writes, rather than the folder the dashboard is launched from. `RESOLVE_GENRE_BANK` still overrides.
- Windows acquisition upgrades yt-dlp before every probe, refresh and local run. If the upgrade fails it continues on the installed version. Set `RESOLVE_SKIP_YTDLP_UPDATE=1` to skip it.
- NEEDS_MANAS.md now lists only current steps.

## 1 December follow-up after 0e9871b5

The old sample command required the whole production bank and allowed a creator to return in slot six. Samples now plan one approved creator per text reel across the entire batch. The daily reservation and scheduler enforce the production bank independently, including dry runs and pending deliveries. Review reports both gates.

Reading time, the Review estimate and encoder use the same 198 words/minute model plus four seconds, with a twenty-second floor. The planner tries standard-duration texts first. Extended samples reserve distinct mood-matched songs. Long approval belongs to the individual quote and the encoder checks it again. Review ranks pending copy, presents the reason and preserves manual approval.

The previous harvester printed checkpoint totals without distinguishing today's rejected posts from earlier work. It now processes YouTube first, defers anonymous Instagram failures, and atomically writes per-creator yields, current reasons and checkpoint counts to harvest-report.json. Windows results and live Gemini scores require the office environment.

Local regression: 119 tests ran, 117 passed and two opt-in tests skipped. Six real FFmpeg samples used six approved creators, distinct measured media and standard paragraph timing. Tests also cover explicit long approval at selection and encoding, song compatibility, identification of two F1 speakers, Gemini response validation and fallback, and an Instagram login-wall fixture that preserves the YouTube candidate and writes the reason to disk.

## Historical 1 December office failure

The shipped seed list contained only @yanoborn2. A successful channel received priority 3 ahead of the only exploratory search. Fetch failures and format rejections on the PC cannot be reconstructed from Git. Discovery now covers 15 YouTube pages and 15 distinct Instagram creators with individually sourced post links and public play counts, lists bounded channel pages first, balances processing by attempts, limits accepted candidates per creator and reports cumulative yields including zeros. Previously format-rejected jobs are retried once. Multi-sentence paragraphs and passages of 26+ words fit dynamically and receive full reading time. Review shows cumulative creator shares. The harvest log also breaks out this run’s yield, failed listings and per-channel rejection stages.

Each sample called enqueue(1), resetting its offset to zero. All failures occurred in text selection before mood matching could replace the initial clip and song. This explains identical failed-row paths for any library size. The actual PC inventory and approvals live outside Git. Review and the CLI now report existing files, approval shares and format readiness and plan the whole sequence before inserting rows.

Validation on Linux: 114 tests ran, 112 passed, two opt-in tests skipped. The office CLI regression first rejected an empty bank and then an approved bank with zero valid F4 splits. Both created zero rows. It imported a verified 12-file fixture bundle, replayed the same import, and encoded P/L/F4 twice with six distinct measured clip IDs and six distinct song IDs. FFprobe confirmed the long paragraph ran past 45 seconds. All six outputs reached Review. The multi-source harvest test measured capped yields for two channel feeds and an Instagram pin, retained the zero-yield creator, and measured zero new rows on restart. Fixture approvals and source play counts do not measure the office approved bank. The office handoff is the first section of NEEDS_MANAS.md.

## Historical priority — 26 November

Hourly continuation enabled in the new conversation and verified. Previous Resolve schedules are paused.

Creator Review now reads optional local seed and candidate JSONL. Approval, creator cap and recent-creator exclusion have fixture coverage. Measured a 110-word FFmpeg/libass frame at 1080×1920: 12 visible rows, 901 pixels wide, y=493–1216, 50 ASS units with 125% scaling. Reading time 37.3 seconds. Source remains internal.

Shorts harvester and editable seed list implemented. Three fixtures passed for detector short-circuit, literal cleanup, deduplication, quota persistence and pending-item restart. Live OCR reproduction and discovery counts require the Windows PC. No measured new-creator count yet.

Windows local acquisition now imports verified bundles directly into an external dashboard state and reads that inventory on subsequent runs. Ten consecutive Review jobs completed with a mock encoder: ten distinct clips and no song repeated in its preceding five jobs. Real 30/20 inventory counts are pending.

Five harvester fixtures now pass, including real blank/text image detection and capped Gemini dispatch to EasyOCR. Failed network jobs are deferred to the next invocation. Discovery now checks Shorts redirects for search hits and distinguishes recovered seed texts from new candidates.

Local acquisition now screens a separate dark-cinematic search pool with CLIP and measures song mood during import. Five acquisition/vision tests passed. NEEDS_MANAS.md starts with external Python 3.11 setup, local inventory, detached harvester/log, Review approval and the six-output batch.

The encoder integration test produced ten consecutive Review MP4s using FFmpeg and fixture media. All ten clip IDs differed and the five-song exclusion held. The 110-word stress MP4 measured 37.333 seconds. Source P boundary fixtures accept 35 and 115 words and reject 34 and 116. Six harvester tests passed, including interruption immediately after the first candidate was committed. Restart processed only the remaining candidate. The log counts distinct seed matches recovered specifically from thumbnails and new creators outside the seed handles.

Full regression suite: 111 tests, 2 skipped, zero failures. The optional ten-encode test passed separately. A clean install initially crashed inside librosa beat tracking with Numba 0.68.1. Pinning Numba 0.63.1 passed all seven music/caption tests and the full suite. Windows installation remains an office-PC gate.

The following acceptance criteria remain the contract. The remaining evidence requires the Windows office PC and editorial approval: nine independently recovered thumbnail texts, observed new creator/text counts, verified footage/song inventory and six approved-source Review renders. See the first section of NEEDS_MANAS.md. No office outcome has been inferred from fixtures.

1. Local candidate bank and authenticated Review approval, archival catalog excluded, optional nine-row seed import, normalized dedupe, 15% active-bank cap at 60+ and five-reel creator window.
2. Creator-centric Shorts harvester, restart checkpoints, detection-first thumbnail vision/OCR, limited Gemini calls with backoff and local fallback, frame recovery, verbatim cleaning, English five-axis classification, candidate review list and stage counts. Test skip, cleaning, dedupe, restart and quota fallback.
3. Office thumbnail evidence: reproduce all nine known rows independently and report actual new creator and text counts.
4. Local acquisition and dashboard import outside OneDrive, no SSH. Verify at least 30 gym/cinematic clips and 20 mood-tagged slowed/melancholic or phonk songs on the PC. Test ten renders with clip and song exclusions.
5. Remove visible credit, support sourced paragraphs at both limits, measure actual 110-word render line count, width and type size. Verify natural F4 only.
6. Windows single-line install, library, detached harvester/log, six varied Review renders and dashboard commands in NEEDS_MANAS.md. No harvested content in git.

## Historical priority — 25 November

Build the sourced quotation library and Quotes dashboard under the 25 November published-quotation decision. Verify 1,000+ distinct entries, format and speaker counts, attribution rejection counts and six new Review renders. Prior generated-copy evidence is historical.

## Previous overnight priority

Continue these units before the earlier machine gates. First replace the entire vignette manuscript with at least 200 distinct one-liners and 100 paragraphs about discipline, effort, sacrifice, becoming, solitude, self-respect, irony and paradox. Use one-read declarative copy and a closing turn. Provide plenty of split reveals. Fit a 75-word paragraph into eight readable lines at roughly 85% width. Render two P, L and F4 each and record the exact text here.

First editorial batch replaced 40 one-liners; each passed the length and sentence validator. Commit a350880 also replaced all 20 old paragraphs. All 20 new paragraphs passed validate_piece and all seven poetry tests passed. Commit 73fe06d finishes the one-liner rewrite. All 201 distinct lines passed validate_piece and 86 passed the F4 split check. Seven poetry tests passed. Commit 86ccf3c completes 101 original paragraphs. All 302 entries are distinct, every entry passed the production validator and seven focused tests passed. Commit 0891b2b fits P using bundled font advances. Rendered a 75-word stress paragraph with FFmpeg/libass at 1080x1920: eight visible rows, 900 pixels wide (83.3%), vertical bounds 594–1116. Seven poetry tests passed. The six rendered texts and office handoff are below.

Independent Gemini judging and least-recently-used exhaustion recovery implemented. Seven focused poetry tests passed, including a mock two-call judge with a theme-fit threshold of four and oldest-paragraph reuse with a warning. Real Gemini evidence is pending.

Then audit all modules, run a README-only fresh Linux install, full suite and static checks, check Windows UTF-8, handles, paths and timezone data, skip the vision fixture without Pillow, exercise every dashboard control and verify Auto eligibility. Record bugs, fixes and tests here. Put single-line noninteractive office commands for pull, install, dashboard and two of each active format at the top of NEEDS_MANAS.md and test Linux equivalents.

Check main for research/m0_pc_results.json without editing it. If present do Stage B and propagate proven routes. Otherwise implement dry-run-gated Instagram resumable and direct Facebook Page file uploads with mocks, verify the one-command health check and draft the evidence-linked M14 handoff. Continue remaining machine-independent work.

## Office handoff draft, 25 November

The [six copy previews](https://chatgpt.com/library?file_id=libfile_65040081fdd88191bcf7ddd35513196c&account_id=personal) were rendered by the sample CLI with synthetic footage and audio to isolate the writing. All six reached Review, and ffprobe identified 1080×1920 H.264 video and AAC audio. A slash marks the F4 reveal.

- **P-1, 20 seconds.** I had a good explanation for every commitment I missed. Most people even accepted the explanations because they knew how much I had going on. It took a friend making fewer plans with me to teach me that being understood was different from being trusted.
- **L-2, 10 seconds.** Discipline is easier to keep when a bad day has its own smaller plan.
- **F4-3, 10 seconds.** I thought saying yes proved my hunger / but eventually a serious goal required a serious refusal.
- **P-4, 20 seconds.** My plans used to assign the hardest work to a future version of me with unlimited energy. I was kinder to myself today than I ever was to the person waking up tomorrow. Growing up meant giving both of us a fair share of the difficult part.
- **L-5, 10 seconds.** Discipline gave me fewer decisions and somehow more of my life back.
- **F4-6, 10 seconds.** I learned to trust good advice / when I could finally explain why it hurt.

**Fixes and evidence.** A 40-second sustained tone crashed the interpreter during F4 onset detection on two attempts. Commit c51c753 replaced the native peak selector. The steady-tone regression and six renders passed. Commit 293a095 isolates the Pillow-dependent vision test on server installs. All five discovery tests passed with Pillow installed. Pyflakes found one unused import, removed in 0b92152, then passed on tools, tests and production modules.

**Office sample configuration.** The sample CLI ignored process environment overrides used by the dashboard, so the same terminal could select different Whisper or Gemini settings. The CLI now uses the same precedence as the dashboard. All seven scaffold tests passed, including a CLI regression with conflicting model settings.

**Windows text portability audit.** Added explicit UTF-8 to 14 fixture read/write calls across seven test modules. The shell probe runner also reads both JSON inputs as UTF-8 and closes the result file before moving it. Python compileall, shell syntax, 7 scaffold tests and 20 probe tests passed.

**Latest Linux verification.** A fresh venv with only the README server requirements ran the full suite at ecfb8cd. Of 100 tests, 98 passed and two skipped (Pillow vision fixture and sandboxed Chromium acceptance). The Windows probe report was absent from main.\n\n**Bundle retry fix.** The inbox receiver classified a temporary file access failure as a rejected media bundle. It now keeps the file for the next scan and continues with other ready bundles. Seven acquisition architecture tests passed, including a simulated sharing violation followed by successful retry and the existing corrupt-checksum rejection test.

**Operator checks.** The fresh README server install started successfully. Login and all eight authenticated dashboard pages returned success. The HTTP controls and format readiness tests passed. The browser attempt failed before navigation because the host denied Chromium a socket. After local upload integration, Linux discovery ran 97 tests with 95 passing and the optional vision and browser checks skipped.

**Go-live sequence.** Start with the office commands in NEEDS_MANAS.md (b069199). Check the office Whisper previews and approve the writing. Run the Windows residential probe and verify the first library transfer. Run the health check and sandboxed dashboard acceptance on AnalyticsDashboard. The health CLI reported FFmpeg and ffprobe usable on Linux and explained both missing provider evidence and the unavailable browser; 184f980 adds exit-status coverage. Enroll the dedicated Telegram bot and Meta accounts, then explicitly approve a first live test. Commit 42e4a75 tested direct local MP4 uploads for Instagram and Facebook against a fake Graph server. Hosted URLs remain optional. Machine and account checks remain open.

## Resume checkpoint

First missing input is `research/m0_pc_results.json` from the Windows residential connection. Once committed, analyze the per-target results in RESEARCH.md. The updated probe records fixed denominators on each checkpoint. A regression using the real 20-item corpus and a simulated first-target challenge verified one acquisition call, 19 skipped targets and zero verified out of ten for each kind. This is report evidence only. The Linux suite ran 95 tests with 94 passing, including bundle import through approved dry-run delivery. The opt-in browser test was also attempted separately and Chromium failed before navigation because the executor denied a socket. AnalyticsDashboard acceptance stays open.

24 November 2026: poetic rotation and the eight-sample Review batch are implemented. Local proof is in `research/poetic_review_samples.json`. Download [the eight MP4s and portable dashboard state](https://chatgpt.com/library?file_id=libfile_f7ba8566cd5c8191ae4a4a8c6718173e&account_id=personal). Next live checks are the Windows discovery refresh with actual CLIP predictions, a five-candidate response from the configured unbilled Gemini project, and the office-PC F1 preview with its selected Whisper model.

Windows PC acquisition supersedes the Lightsail download gate. Run `tools.pc_acquisition probe` on the designated Windows PC and commit `research/m0_pc_results.json`. The old Lightsail diagnostic remains historical evidence. Use NEEDS_MANAS.md for the PC probe, SSH enrollment and production configuration.

## Milestones

- [ ] **M0 PC research gate.** Stage A: implement the Windows probe and verify it handles challenges and writes complete reports. Stage B: analyze the committed residential Windows results in RESEARCH.md. Report verified downloads for all 10 song and 10 video targets, primary/fallback routes, song durations within 3 seconds and video at 720p or better. Report replay markers and verified energy fallbacks per item, preview availability and unknown offsets explicitly. Record any blocked or failed target without counting it as success. Retain the competitor study and F4 evidence criteria. Lightsail results do not count toward the gate.
- [x] **M1 Scaffold.** Fresh repo, runtime config and .env.example, logging, folder layout, automated tests and README. Exercise normal startup and invalid config, local runtime directory creation and repeat startup.
- [ ] **M2 Downloader.** On Windows, verify yt-dlp as primary, converter fallback on ordinary failures, challenge handling, isolated ffprobe validation, and the configured registry and health behavior. Verify the Lightsail runtime only imports checked bundles.
- [ ] **M3 Song library.** Source from public Spotify playlist pages and articles, dedupe and rank gym phonk and gym edits first, followed by frequency and recency, select and record cross-checked timestamps, download correct versions and cut. Prove 30+ songs with verified segments.
- [ ] **M4 Video library.** Source, rank, select and record cross-checked timestamps, download and cut physical-training footage. Acquire speech, movie and podcast audio separately for F1. Prove 30+ video clips with verified training segments.
- [ ] **M5 Refresh.** Run the Windows acquisition weekly and on demand, upload bundles over SSH, verify import and idempotence, and prove the server alerts after nine days without a verified bundle while continuing to use its library.
- [ ] **M6 Captions.** Verify clean real-speech word timestamps and centered, sentence-case F1 phrase highlights. Legacy voice samples remain optional.
- [ ] **M7 Render.** Verify two real-media Review previews each of P, L, F1 and F4 with text, duration, audio, footage match and readable caption placement. Preserve placeholder posting protection.
- [ ] **M8 Telegram.** Verify preview and Approve, Reject, Regenerate and Muted actions with real Telegram evidence. Verify duplicate and unauthorised actions do not change state.
- [ ] **M9 Posting.** Implement a dry-run and a new Meta app adapter for Instagram and Facebook, with a clean future YouTube adapter slot. Verify platform integration within explicit posting approval.
- [ ] **M10 Runner.** Prove two reels/day by default, configurable slots, week-one approval mode, explicit auto mode, format A/B and performance-based choice, and restart recovery without duplicate posts.
- [ ] **M11 Performance.** Track views and observed/inferred mute signals by reel, song, clip and format. Prove ranking feedback and record the baseline used for inferred mutes.
- [ ] **M12 Dashboard.** Password login and automated end-to-end proof for every control with runner on and off. Exercise make N (auto or selected format), URL creation, approve/reject/regenerate/delete, queue reorder, caption/hashtag edits, library preview/pin/retire/timestamp rerun, registry health/enable/disable/retest, settings, runner start/stop, logs/failures and performance by reel/song/clip/format. Routine review actions update without page reloads.
- [ ] **M13 Hardening.** Prove retries, Telegram failure alerts, one-command health check including registry, full library-refresh-to-dry-run end-to-end test and AnalyticsDashboard deployment script after deployment choices are made.
- [ ] **M14 Handoff.** Record working features with proof, pending user actions, known weaknesses and exact go-live steps here.

## Completion protocol

On every resume read the four root handoff files first. Continue the first unchecked, unblocked item. After each finished unit, run tests, record evidence here, commit and push to main. Before any tick, run the full suite and audit the unit against every criterion, including applicable bad inputs, dead sites, empty results and restarts. Fix failures and record the audit below. Mocks do not count as proof of real downloads, integrations, renders or server behavior. Near a usage limit, checkpoint and put the exact next action at the top.

## M1 audit

The full suite passed with six tests via `python3 -m unittest discover -s tests -v`. It exercised normal startup, restart with existing state, environment precedence, malformed and duplicate configuration, invalid log level and unusable state path. Compileall and staged whitespace checks passed. Git ignore matched the local .env, a sample media path and Python cache.

## M0 Stage A checkpoint — partial

The self-contained probe implements bounded, isolated direct downloads, ffprobe container/stream and resolution validation, an audio-energy smoke test, and public watch-HTML replay detection. It marks the output as smoke scope. The full suite has 11 passing tests, including duration tolerance, low resolution, nonmedia stream rejection, empty and silent audio, absent heatmap and visible challenge text. The code still needs the matched test corpus, provider adapters, headless and social timestamp comparisons, a live Gemini check when eligible, and the complete competitor study. The local Chromium launch failed before navigation because socket creation was denied. This is an executor limitation, not evidence of a remote browser or IP block.

Real local probe evidence in `research/m0_local_smoke.json`: HTTP downloaded and ffprobe verified one 372.715-second MP3 (8,945,229 bytes) and one 1920×1080 MP4 (11,916,526 bytes). FFmpeg decoded both and found RMS peaks at 351s and 9s respectively. SampleLib audio returned 301 and was recorded as a failed attempt. The YouTube watch page returned 200 with no parseable replay markers. This run establishes local smoke behavior. The server gate remains open.

## M0 Stage A matrix checkpoint

The probe now schedules 10 publisher-referenced epic tracks and 10 Blender open films with matching watch IDs. It records direct controls, MP7/noTube/DirectYT browser candidate outcomes, public watch HTML and headless replay observations, optional billing-disabled Gemini grounding and grounded timestamp requests, social links mapped to the exact upload where available, and audio-energy checks. Social coverage is partial because the benchmark currently has no verified per-item social links. The browser recipes require live server confirmation. Reports checkpoint after each item and include explicit skips, verified counts and fixed denominators.

13 automated tests passed. In the two-item diagnostic (`research/m0_local_matrix_sample.json`), one in-range publisher MP3 and one 1280×720 publisher MP4 passed real download and media validation. Plain HTTP returned 200 for the MP7 landing and 403 for the noTube and DirectYT landings. Chromium failed to start in this workspace, so the diagnostic proves no converter results. A 20-item HTTP-only diagnostic is in progress. Stage B and the 10-account study remain unchecked.

The browser candidate audit checked the current public page markup. The noTube page uses numbered first-party service origins, so the browser allowlist now permits those exact HTTPS origins and rejects deceptive lookalikes. Reports include the Git revision and FFmpeg/ffprobe versions so server results can be tied to the probe revision. The full suite passed 14 tests.

The full local HTTP diagnostic finished all 20 rows (`research/m0_local_http_matrix.json`). The publisher controls verified 10/10 audio files within duration tolerance and 7/10 videos at 720p or better. Three video downloads timed out. Audio energy selected offsets for all 17 verified files. Sixteen watch pages yielded no replay markers and four returned HTTP errors. Headless conversion was excluded from this run, so these counts are publisher and timestamp evidence only. Full suite passed 15 tests. The current probe adds outcome summaries and uses a verified converter's audio when the publisher control fails. The documented commands use a full run with browser enabled.

A bounded repeat of the three timed-out publisher controls verified Agent 327 and Spring at 720p or better. Caminandes: Llamigos timed out again. The first-pass rate remains 7/10, and nine distinct video controls verified across the two runs. The current schema's two-item diagnostic completed successfully, recorded its code/tool versions, and reported a Big Buck Bunny transfer timeout where the earlier run had succeeded. These are local transport observations. Await Lightsail for converter and network conclusions.

## M0 target corpus revision

The target matrix now uses 10 gym-edit tracks from public Spotify workout playlists and 10 motivational movie, podcast and speech uploads. It measures 8 dual-format converter candidates and 2 additional direct MP3 leads. Two direct pages have matched tracks, and remaining direct rows explicitly record missing matches. The prior 20 publisher items run separately and contribute zero to converter gate counts. Python 3.10 fails before probe startup. Chromium preflight exited clearly on this workspace's launcher restriction. The full suite passed 17 tests including the fixed target denominator and baseline separation. Provider availability and browser conversion remain pending real Lightsail measurements.

## M2 site-agnostic foundation

The runtime now has a JSON provider registry, stream adapter interface, health-weighted rotation, bounded staging and ffprobe checks for actual container, streams, duration tolerance and video resolution. Fixture tests cover disabled and unavailable adapters, fallback ordering, duplicate names, cleanup on failure and the size limit. Real FFmpeg/ffprobe tests cover exact three-second tolerance, wrong duration, HTML rejection and 360p versus 720p. M2 is unchecked. Production site adapters, live evidence, persistent health, cache and scheduled health checks remain for Stage B and later work.

The revised two-row HTTP-only diagnostic completed against LOS VOLTAJE and the Rocky Balboa speech. Both watch pages returned HTTP 200 without parseable replay markers. Three old landing URLs returned 200, six returned 403/503, and Loader redirected to a canonical first-party page. The probe now uses that canonical URL. This was a local diagnostic with Chrome disabled, so it supplies no converter or Lightsail success evidence. The full suite passed 22 tests after the M2 foundation and the final probe preflight changes.

## Provider-independent clip groundwork

Added a clip-window planner that keeps a candidate timestamp in bounds, preserves lead-in where possible, and handles short source media. Added tests for both edges, short media and invalid timestamps. All 25 tests passed. Recorded the successful AnalyticsDashboard AppArmor setup and the M13 deployment and health-check requirements in DECISIONS.md.

## M0 Stage B first report

AnalyticsDashboard's completed report measured zero verified downloads and zero selected timestamps across the 20 motivation targets. Chromium launched and the separate controls verified 10 audio and nine video assets. M0 and M2 remain unchecked. See RESEARCH.md for the per-provider breakdown and re-probe priorities.

The probe now distinguishes browser landing, form interaction, result-link lookup and media transfer failures. Result-link diagnostics include fetch/XHR status codes without request URLs or response content. The local suite passed 25 tests. Live browser outcomes still require a diagnostic run on AnalyticsDashboard.

## M6 caption groundwork

Added clip-relative SRT export from timestamped transcription cues. It clips cue timing at both boundaries and rebases to the exported clip. All 27 local tests passed. This is subtitle groundwork. Real transcription and word highlighting remain unverified. The separate Lightsail diagnostic had not arrived on main.

## M7 vertical framing groundwork

Added an FFmpeg center-crop filter that accounts for source display aspect ratio. Real local FFmpeg runs produced 1080×1920 square-pixel output for standard landscape and anamorphic fixtures. All 28 tests passed. The full renderer and editorial checks remain open.

## Server runner and replay parsing groundwork

Added an opt-in server runner and handoff notes, including no-paid fallback tradeoffs. The queue can select only a bounded probe job. Executable probe code comes from a separate locally reviewed checkout. The replay parser now decodes complete heat-marker objects instead of dropping objects containing nested metadata. Live replay availability and server runner execution remain unverified.

Queued the two-target Chromium diagnostic as `m0-browser-diagnostic-01`. It can run once the AnalyticsDashboard runner is installed and points to a reviewed checkout that includes the updated probe. Its separate report will appear at `research/server_jobs/m0-browser-diagnostic-01.json`. Added a regression test for nested replay marker metadata. All 29 local tests passed. No live execution or download success has been verified.

## Provider and local pipeline follow-up

MP7 now follows its source-observed asynchronous JSON flow. CnvMP3 and YTHD use targeted public controls. Loader is skipped because the current script advertises a proof-of-work challenge. Recorded HTTP checks for additional audio/video leads in RESEARCH.md. HTTP listing responses do not qualify a route for production.

Added local vertical MP4 rendering, Telegram reviewer/chat callback validation, and a read-only loopback dashboard for probe reports. A first TTS benchmark generated local WAVs with three Flite voices on the same script. This is one engine and does not satisfy the three-engine or listening requirements. All 30 tests passed. Live provider tests, Telegram transport, and authenticated dashboard controls remain open.
A two-second render from the SampleLib publisher control produced H.264 at 1080×1920 and AAC audio, verified with ffprobe.

## Dashboard controls groundwork

The loopback dashboard now renders batches from configured local media, persists approval decisions in SQLite, and starts or stops a worker that processes queued renders. Stop lets the active render finish. These controls use the local renderer. Live sourcing, posting, password login and full dashboard acceptance remain open.

## A. Four-target server diagnostic

Queued `m0-browser-diagnostic-02` with browser enabled and two targets per media kind. A fresh ID prevents the previous one-per-kind report from suppressing execution. Use a reviewed checkout containing the rewritten adapters and replay parser. The probe runs the existing provider matrix, including MP7, CnvMP3 and YTHD. Server execution remains pending.

## B. Dashboard authentication and review actions

The loopback CLI now requires a salted scrypt password hash, issues an expiring HttpOnly and SameSite session cookie, supports logout, and locks login for 60 seconds after five failures. The review queue supports regeneration as a separate candidate and soft deletion. Tests exercise lockout, expiry, logout, real regenerated output state and invalid review transitions. The remaining dashboard controls and complete milestone test are open.

Dashboard URL submission now calls the downloader interface and returns an explicit error with the default empty provider registry. Caption and hashtag edits persist in SQLite. The posting queue accepts an exact permutation of approved reel IDs. The HTTP test covers these controls with the worker stopped and running, including invalid URLs and duplicate order IDs. Library, registry, settings, logs, performance and no-reload updates remain open.

Dashboard settings now persist validated posting slots, daily volume, approval mode, refresh cadence and F1/F2/F3 weights. Routine forms submit with fetch and replace the pipeline section in place, while login/logout use normal navigation. The full 32-test suite passed, including persisted settings across a fresh Pipeline instance and rejection without mutation. Scheduler consumption and interactive browser verification remain open.

Dashboard clip and song libraries now support file preview, pin, retire and real FFmpeg energy timestamp detection. Clip pin and retirement affect batch source selection. Local song entries can be loaded with `--song`. The HTTP integration test checks actual WAV bytes and energy detection with the runner off, rejects a clip with no audio, and verifies retirement and blocked re-pinning with the runner on. All 32 tests passed. Registry controls, logs and performance are still open.

Dashboard site registry now persists enable/disable choices and honors them for configured runtime download adapters. The retest action atomically writes a distinct, two-per-kind probe job in the runner's existing schema. The job still needs publication to the queue branch and a running server worker. The full 32-test suite passed, including unknown-site rejection, persisted toggles, and job creation with the render worker stopped and running. Logs, performance fixtures, and a complete dashboard acceptance test remain open.

Dashboard now displays measured probe success as provider health, recent persisted control outcomes and render failures, and clearly labeled fixture views for reels, songs, clips and formats. The full suite covers escaped fixture text and rejected actions in the audit log. Complete runner-on/off browser acceptance remains open.

The dashboard integration suite now runs over loopback HTTP with actual password login and logout, a session cookie, FFmpeg media, and both initial runner states. It checks that anonymous and logged-out mutations fail. The full 32-test suite passed. Browser execution of the in-place JavaScript and the server retest handoff remain unverified, so M12 remains open.

## C. Measured word caption groundwork

Added a Whisper adapter that requests word timestamps from clean speech, and clip-relative ASS output with bold hook text and per-word highlight events. Tests verify adapter arguments and exact timing on known cues, including clipping and escaping literal ASS control characters. Real Whisper inference and the three-engine TTS comparison remain open. The browser acceptance check still fails before navigation because the local Chromium process cannot create its singleton socket under the executor restrictions.

Three distinct local engines generated WAVs from the exact same script. Flite SLT produced 13.335s, eSpeak NG en-us 13.710s, and Piper Lessac Low 12.496s. CPU faster-whisper tiny.en produced 44 measured word cues per engine from the clean PCM before mixing. See research/m6_tts_local.json for timings and sample hashes. WAVs are archived outside Git as Resolve-M6-TTS-Samples.zip. Piper is provisionally integrated as the synthesis default. Human listening and server evidence remain open.

Audit: 36 tests passed. Literal punctuation and filenames with commas synthesize successfully. Empty text, embedded NUL and unsupported engine names fail without replacing an existing sample. Real inference found that the installed PyAV no longer accepted a decoder option used by faster-whisper. The local adapter now explicitly decodes mono 16 kHz PCM with FFmpeg and all three transcriptions succeeded.

## D. Publisher baseline renders

Produced three reels for each of F1, F2 and F3 using Blender's Tears of Steel and Kevin MacLeod's Strength of the Titans. The nine local paths, hashes and stream checks are in research/m7_baseline_local.json. ffprobe confirmed 1080×1920 H.264 and AAC at 22–23.2 seconds. F1 uses the open film audio with a sidechain-ducked song, F2 uses the song and a quote, and F3 uses Piper speech and a sidechain-ducked song. The speech variants burn in clean-source Whisper word events and pass the automated final-word boundary check. A human audit of caption accuracy and scene endings and proof on target media are still open.

Audit: rejected a final word crossing the cut, a transcript ending without sentence punctuation, and a short source. Verified the previous completed output remains intact after each rejection. A real Whisper output contained zero-duration tokens. The ASS writer now skips those tokens without shifting neighboring cues, covered by a timing regression test.

## E. Telegram review transport

The Bot API client sends a video preview with Approve, Reject, Regenerate and Muted controls, then polls and acknowledges callbacks. The loopback Telegram API test verified the multipart preview and all four actions against SQLite pipeline state. A forged reviewer, forged chat, conflicting review, duplicate callbacks and replay after reopening the database caused no extra mutation. Regenerate creates one replacement and dispatches the local renderer. The test spies on that handoff and the dashboard integration covers the real render separately. Live transport and deployment configuration remain open.

## F. Meta Graph posting adapter

Implemented Instagram reel container creation, bounded status polling and publication, plus Facebook Page upload-session creation, hosted file upload, status checking and finish. The dry-run path returns receipts without network traffic. The Publisher protocol leaves the YouTube slot open. Local fake Graph responses exercise successful sequences, both forms of rate-limit response, a processing error and timeout, and rejection of a foreign Facebook upload origin. Live publication additionally requires a pipeline authorization and an HTTPS media URL. Actual Meta integration remains open.

## G. Approval-aware posting scheduler

The SQLite posting ledger reserves daily slots and each platform delivery independently. The scheduler reads the dashboard settings, enforces Telegram approval in week one and whenever approval mode is selected, and isolates dry-run reservations. The restart test interrupts the outbound dispatch after claiming it and verifies that reopening the database does not send it again. Uncertain attempts stay held for reconciliation. Tests also cover two slots, the explicit auto switch after week one, and the format selector's exploration and performance weighting. The scheduler can run an interruptible loop. Wiring that loop to production media generation and live posting is still open.

## H. Performance tracking and feedback

Added immutable reel/song/clip/format attribution, ingestion of comparable 24-hour view snapshots, peer baselines, and distinct reported versus inferred mute flags. Exposed fixture and measured dashboard rollups, plus song and clip ranking multipliers and format observations. The existing batch clip selection now uses measured feedback after operator pinning. The format selector reads performance when supplied through the pipeline. Fixture tests check low-view and reported mutes, aggregation and feedback, early snapshots and attempts to change source attribution. Live insights ingestion and integration with live song selection remain open.

## I. Refresh cadence and scheduler wiring

The scheduler runs independent song-library, clip-library and provider-health refresh hooks, including when no publishers are configured. SQLite persists success, attempted time, failure and an active claim for each job. A failure in one hook does not suppress either of the others. Tests cover retry after failure and restart, month-end clamping, weekly intervals and scheduler dispatch. Live source and provider callbacks still depend on the library and server gates, so M5 stays open.

## J. Hardening and local dry-run path

Added bounded retries for idempotent Meta status and Telegram polling requests. Uncertain outbound publishes remain held in the scheduler ledger. Telegram failure alerts can be attached to the scheduler; fake HTTP tests cover alert delivery and a transient Graph status failure. Added a one-command health check and AnalyticsDashboard deployment draft with a scoped AppArmor profile and unprivileged Chromium preflight. Shell syntax passed. The local health check measured working FFmpeg and ffprobe, zero verified target providers, and a missing Playwright Chromium bundle. Host profile installation remains unverified.

The dry-run acceptance test runs the scheduler refresh hooks, registers a local song, queues a site-health retest, makes a real F2 reel from the libraries, requires a Telegram approval record, then records separate Instagram and Facebook dry-run receipts. A repeat tick produces no duplicate receipt. Dashboard batch creation now accepts Auto, F1, F2 or F3 with a configured local renderer. Explicit format requests fail clearly if it is unconfigured. The full suite passed 50 tests and the code audit found no committed media or credentials. Network flows tied to real source discovery and posting remain open.

## K. Operator guide

The README now documents startup, local password setup, renderer dependencies, the dashboard controls, stored settings, every .env.example key, CLI options and the remaining AnalyticsDashboard and platform integrations. Checked the CLI help and compared key names with .env.example. The recurring task's current hourly prompt is recorded in DECISIONS.md.

## M2 persistent transport groundwork

The provider-independent downloader can now retain health and cache records in SQLite. Cache hits are rechecked with ffprobe and respect provider enablement. Cache keys include the reference duration. The health check measures every eligible provider without using cached transfers and removes its probe media afterward. Retries apply only when an adapter explicitly classifies a failure as transient. Tested restart cache reuse, corrupt cached media recovery, independent probes, and retry behavior. Production provider promotion is still blocked by Stage B.

## M3/M4 provider-independent catalog and cutting

The public HTML parsers read Spotify's embedded playlist metadata without its API and canonicalize watch links from public articles, including legacy embeds. A live local GET and parse returned 100 distinct tracks from the GYM PHONK playlist, including LOS VOLTAJE at 99.285 seconds. The Statement of Intent article returned three distinct watch IDs. Catalog ranking deduplicates repeated mentions, weights newer independent pages, preserves edit version names and accepts measured performance penalties. Timestamp selection rejects out-of-range candidates and requires an audio peak to corroborate social or grounded Gemini suggestions.

The segment cutter validates the full source version before it writes output, then verifies the cut's streams and duration. Local proof: Strength of the Titans produced a 22.047s MP3 at a planned 22s window. The SampleLib control produced a 4.004s, 1920×1080 MP4 at a planned 4s window. The Blender film's source was 1280×534 and was rejected by the production download/cut validation, while remaining usable as a local renderer control. This is publisher evidence. Production source retrieval, viral timestamp coverage and 30 verified segments per library are still open.

Baseline archives retained outside Git for editorial review. [Three TTS samples](https://chatgpt.com/library?file_id=libfile_001ff68cd7608191a733f972d8eb102d&account_id=personal) and [nine publisher reels](https://chatgpt.com/library?file_id=libfile_3a64c33c517c8191b34476163738d6a3&account_id=personal).

## M12 browser acceptance harness

Added an opt-in Playwright test that signs in, drives controls in both initial worker states and checks an in-page marker survives the routine updates. The sandboxed system Chromium run in this workspace exited before navigation because its singleton socket was denied. The standard suite exercises the dashboard over loopback HTTP and skips the opt-in browser test. NEEDS_MANAS.md has the exact command for the host with working sandboxed Chromium.

## Operator service assembly

Added a runner entry point that opens the dashboard's state, schedules both Meta destinations, and optionally sends and polls Telegram review previews. A locally approved reel can still be previewed and confirmed in Telegram without changing its queue position. SQLite claims prevent duplicate preview sends. Failed or interrupted sends remain visible for reconciliation. The CLI ran a credential-free local tick, and the tests confirm it stays dry-run even when the environment says false unless the live flag is explicit. Real platform availability, live fetchable video URLs and provider-backed automatic generation remain open.

## M0 focused server re-probe and adapter corrections

The pending job is now m0-browser-diagnostic-03. It selects MP7, CnvMP3 and YTHD on two audio and two video targets and retains replay checks. It supersedes the earlier full-provider diagnostic. The runner accepts only those three optional provider names, rejects arbitrary flags, and keeps the existing limit and hard timeout. If Chromium cannot start, the matrix records the failure class and finishes plain HTTP checks. The separate --check-browser command still fails on a Chromium startup problem.

Observed MP7's live submission returns a numeric job ID. The original HTTP adapter expected a string, so it dropped valid queued jobs before polling. It now recognizes positive numeric IDs and tolerates bounded transient poll failures. CnvMP3's published script creates a same-origin iframe for its results. YTHD renders a public ClickAPI iframe. The browser adapters now look inside those bounded result frames and stop if a challenge is detected. Source inspection confirms the frame routes. Lightsail verification is pending.

The initial focused local run completed with no watch HTML replay markers on all four items. Chromium could not start because the workspace denied its singleton socket. Separate discoveries and verified publisher control downloads are listed in RESEARCH.md. Neither the control downloads nor the four-target diagnostic can satisfy the server gate.

## M0 live local replay parser verification

Fixed the current watch-data shape. Replay points are now read from the macro markers for the requested video, with the previous renderer parser retained for older HTML. A fixture proves that chapters and another upload's peaks cannot take precedence. Real plain HTTP extracted replay peaks from 10 of 10 target songs and seven of 10 target videos. The per-target evidence is in research/m0_replay_local.json. The next AnalyticsDashboard checkout must include this revision. Server replay and download gates remain open.

## M7 encoded output audit

New full-format outputs use 30 fps H.264 and 48 kHz AAC. The real FFmpeg test verifies the output profile, checks the highlight pixels at an active word event and their absence after it, and measures attenuation of the song tone during speech. The archived publisher proof retains the earlier encoding profile and its original hashes. Actual target media and editorial sign-off remain open.

## Server probe revision guard

Diagnostic 03 now waits for the reviewed checkout to contain the current replay parser before spending a Lightsail run. The runner also rejects local changes to the probe and its corpus so the reported Git revision is meaningful. The server report is still pending.

## M2 registry validation audit

Invalid registry rows now report their entry number. The test covers missing fields, non-object rows, and invalid kinds including objects whose keys previously passed as a list of media kinds. The full suite passed 65 tests with one browser acceptance skip. Live provider verification still depends on the Lightsail report.

## Combined alternative-route diagnostic

Job 04 supersedes job 03 and probes all nine route names on two songs and two videos, with replay checks. The local metadata sweep found ten Deezer matches and three iTunes matches. Track-relative preview offsets remain unknown. No new full-media route was verified locally. See RESEARCH.md for instance outcomes and the per-song comparison.

## M12 dashboard redesign

Implemented eight offline dashboard pages with persistent browser theme, live render and runner status, inline review players and shortcuts, reorderable queue, library previews and waveforms, source health, settings, charts and filterable logs. Closed temporary output handles before cleanup and joined the render worker at shutdown. Added tzdata and Linux/Windows CI.

Linux suite passed 68 tests with the opt-in browser test skipped. Forced the tzdata fallback and resolved UTC and Asia/Kolkata. Authenticated HTTP tests cover page routes, range requests, waveform and render status. A sandboxed browser attempt failed before navigation when this workspace denied its singleton socket. The AnalyticsDashboard acceptance test now saves 16 screenshots under research/ui_screenshots/ when it runs successfully. A real Windows run and AnalyticsDashboard browser acceptance remain open.

## Windows acquisition architecture audit

Verified locally using real FFmpeg fixtures for import, render and dry-run delivery. The architecture tests exercise tampered bundles, a rejected challenge, stale alerts, dependency-based Auto and silent F1. Windows acquisition, residential provider performance, SSH delivery and live Telegram remain open. The probe records preview availability. Automatic discovery and local frame screening superseded the original reviewed-catalog refresh. Live preview overlap measurements await the PC run. The six new audio samples are kept outside git. Full suite: 75 run, 74 passed, 1 sandboxed browser acceptance skipped. An explicit local browser run failed before navigation when this executor denied a Chromium socket. AnalyticsDashboard browser acceptance remains open. Compileall, shell syntax and diff checks passed. No live milestone was ticked.

## Automatic acquisition

The Windows refresh now builds its candidate list from public feeds and YouTube metadata, reads the imported library inventory over SSH, ranks and deduplicates candidates, and applies a five-frame CLIP screen before packaging accepted clips. Optional pins use the same screen. Fixture verification covers feed extraction, ranking, cross-session identities, inventory export and FFmpeg frame extraction with deterministic classifier scores. Windows provider yield, real CLIP decisions, and SSH acceptance remain pending.

Linux suite: 78 passed, 1 sandboxed browser acceptance skipped. Compileall and staged whitespace checks passed.

## On-screen caption rebuild

F2 now generates a hook and 2–4 timed lines. F1 and F3 generate a hook alongside their speech captions. Gemini 2.5 Flash uses the configured key, and the 512-line local bank covers API failures and duplicates against the most recent 100 text-bearing reels. Review edits render a new review copy and invalidate approval of the old preview. Anton, Bebas Neue, and Montserrat Black are available as presets. Deno 2.3+ is checked on Windows.

Rendered and probed three matched 1080×1920, 22-second comparison MP4s in `research/caption_presets/`. They use a synthetic test pattern and bass pulse. [Preview ZIP](https://chatgpt.com/library?file_id=libfile_44ac215cfbe8819180ed26e8ae3def9e&account_id=personal). Live Gemini and Windows runtime checks remain pending on the owner's machines. No milestone was ticked.

Linux suite: 84 passed, 1 sandboxed browser acceptance skipped. Compileall and staged whitespace checks passed.

- F1 segment selection now transcribes the full source and bounds every candidate to complete sentences. The focused fixture test passed.

- F1 uses a separate library speech asset over training footage. The local dashboard accepts repeatable --speech flags. Acquisition architecture tests passed.

- Speech captions now keep 3–5 words in view while the accent follows spoken words. Caption tests passed.

- F1 scores songs using tempo, energy and Gemini mood when available. Review shows the selected passage and music reasoning. Mood-distance test passed.

- Explicit --hook and --quote override on-screen generation and trigger a Review warning. Caption tests passed.

- F4 uses friction, an 8-second training jump cut and a next-session action. A conservative bandit prior gives it a low initial share. Exploration test passed.

- Configured F3 uses Kokoro and defaults to the deeper am_michael read. Settings exposes the voice ID. ONNX Runtime telemetry is disabled before local synthesis.

- Added the local Whisper WER and CPU timing harness plus a Review sample command. Automated review blocked model execution after unexpected Microsoft telemetry egress, so model scores and the speech-format sample verification remain open.

- Local full suite: 87 passed, one browser test skipped. F2 and F4 rendered with Wikimedia sumo deadlift training footage and the existing Incompetech baseline track. Both are 1080×1920, 22 seconds, and in Review state in `state/format_review_text` (IDs 1 and 2). The office PC library was unavailable in this workspace. No publishing was attempted.

## Poetic format transition

First unit: added an original fallback manuscript for P/L and recorded the new format contract. Integration, selection tests and eight Review renders require separate evidence.

### Poetic Review acceptance evidence

- The validated manuscript contains 150 original one-liners and 20 original paragraphs. The five-candidate rubric, concurrent reservation and 200-reel exclusion window apply to active generated text. The earlier punchy bank is isolated to manually requested legacy formats.
- In `state/poetic_review_verified`, IDs 1 and 4 are P, 2 and 5 are L, 3 and 6 are F4, and 7 and 8 are F1. All eight returned Review status, rendered portrait H.264/AAC, and stayed outside the posting queue. The downloadable archive carries the same videos and a separate relocatable Review state.
- The sample pool contained two real tracks and one training montage. All eight matched Kevin MacLeod’s Meditation Impromptu 01. Footage had measured brightness and motion. A subsequent CPU run of the production CLIP tagger accepted the real montage, with a 98.7% aggregate score on its slow-motion lifting prompt. Review includes that post-render audit. Live Gemini and the Windows weekly job remain unverified. The F1 proof used published word-level acoustic alignments on two human LibriSpeech recordings. Whisper remains the production transcription path. Review includes both passages and their selection reasoning.
- The visual audit caught animation in a Wikimedia exercise demo. It was discarded. The delivered montage uses verified live-action U.S. Army training shots, with close-up-only sequences removed. We inspected a rendered paragraph at phone scale and increased type size and shading. F4 reveals on a detected musical event when available, otherwise at midpoint.
- Full unittest discovery ran 94 tests with 93 passing and one browser acceptance test skipped. Tests cover the scoring rubric, fallback lengths, exact history boundary, cross-format deduplication, caption timing, matching, legacy settings migration and exclusion of retired formats from Auto. M6/M7 remain open for office-PC and editorial confirmation.
- Extracted the exported archive in a separate directory and opened it through the authenticated HTTP dashboard. Review returned all eight cards, every MP4 supported range playback, and all packaged source paths resolved.
