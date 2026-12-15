# Resolve decisions

## 15 December 2026 (follow-up) — Cuts without replay data, mix-based targets, F4 crash

Made in a Claude session after the Otto handoff was blocked by ChatGPT's filter.

- **F4 crash root cause.** librosa caches Numba-compiled code on disk. Concurrent writers corrupt that cache and every later process that loads it segfaults until it is deleted, which is why clean-cache reruns passed. Reproduced: 4 concurrent cold starts per round, 6 rounds: the cache was corrupted in 4 rounds and 16 of 42 runs exited 139, including every warm run after a corrupted round. A single writer never crashed. Fix: resolve_pipeline/jit_guard gives Resolve its own versioned NUMBA_CACHE_DIR and a cross-process file lock (plus thread lock) around every librosa import and call. Same stress through the guarded code: 42/42 clean. The music analysis itself is unchanged, so mood thresholds stay calibrated. Rejected: a per-process cache (about 24 s of JIT compile per process on a 2-core box) and replacing librosa with numpy (changes measured tempo, so the energy thresholds would drift).
- **Cuts for songs without replay data.** Acquisition rejected these before download (no_viral_replay), so calm tracks could never reach the library. They are now downloaded and get a structural cut (resolve_pipeline/music_cut): the first full statement of the song's main repeated section, found by chroma self-similarity, only where the track is at its typical level, snapped to a clear entrance within 2 s. A track with no section that stands out gets the first full-level stretch after its intro, labelled as such. Loudness never picks the cut. Stored as timestamp_method structural_section with cut_detail and replay_status; it is usable (eligible_method) but is not viral evidence, and a replay-backed cut wins a tie (+0.05). No usable cut at all means no_defensible_cut. Verified on synthetic songs only: it found the theme within 1 s of its real start and ignored a louder one-off bridge. Untested on real music until the office run; the 5 proof renders are the check.
- **Family targets from the text mix.** Replaces 10/10. Each family needs enough distinct songs that the next 7 days at 2 posts/day need no repeat, and at least 6 because rotation skips the last 5. The 20-song library target splits by the approved texts' mood mix and never drops below that need. Example: 8 quiet / 2 intense texts gives targets 16 quiet / 6 intense. F1 speeches are not in the mix. Review shows the mix, eligible songs per family and shortfall warnings (from cached tags only, so a page load never decodes audio). Server refresh takes the mix via RESOLVE_PC_TEXT_MIX; local mode computes it.
- **Quiet sources.** The 18 published_tracks are a seed list, tried only after the live feeds. Added 4 public playlists, checked live on 15 Dec: 4p6RfR8tMW30BA1263mtme (Slowed songs), 4ygXKlj3M5mVMtOHpNfMlT (SLOWED AND REVERBED SONGS), 5XMPNFBpAD58MqMvfCXkFZ (Viral Sped Up Audios, mostly slowed), 1NW554bqb4WSQ5ytgvjIDi (Emotional Piano Songs). Some slowed tracks are funk/pop edits; the measured-energy veto keeps loud ones out of the quiet family. Every song records discovered_via.

## 15 December 2026 — Block unsuitable music before encoding

Diagnosis on main 84043fc, before implementation

- Reproduced with one option in Pipeline._match_song. Reflective 0.27 selected aggressive gym phonk 0.94 at standard length (distance 1.32). The identical extended request raised ValueError. The cross-family penalty only changed ordering. P, L and F4 call the matcher after reserving a quote. F1 calls it after passage selection. inspect_batch skipped music entirely for standard batches and allowed anything for short slots in mixed batches. Enqueue also favored phonk for a provisional ID, which could appear on a failed card.
- P/L/F4 used stored harvest tags directly. tools/harvest_text asks Gemini vision for mood and energy and defaults to reflective/0.4. The standalone text_mood helper was unused. Its fallback called “I refused to say goodbye. I still miss her in the quiet.” defiant/0.75. This reproduces a classifier risk, not a measured error rate on approved texts. F1 used Gemini passage tags or calm resolve and microphone RMS.
- Song tags measured tempo and RMS on the first 90 seconds, even when the replay peak was later. Title/genre keywords could call a loud slowed edit calm, and optional title-only Gemini could override the audio heuristic. Local PC imports persisted these guesses without Gemini. Server refresh bundles omitted them. Cached tags and imported tags were reused.
- pc_sources.json has 7 Spotify feeds, 3 default phonk, 1 sad phonk and 3 labeled slowed reverb, melancholic and dark academia. The one article admits only phonk/gym/funk terms. Spotify's 45 lookups interleave genres, then rank flattens them by popularity/recency. Matching requires title, artist and duration within 3 seconds. Local acquisition stops at 20 total even with zero quiet tracks. Weekly refresh has a shared cap. No mood minimum. chosen_timestamp prefers replay, then in this path falls through to loudest audio. No genre rejection there, but a loud section need not be viral. Reports omit successful songs and playlist/lookup attrition.
- Git has zero live library files, approval databases or weekly reports. The M0 probe has 10 historical song targets (6/3/1 from the first three feeds, 0 from the four added feeds). It cannot establish live counts, whether later downloads succeeded or why any particular feed failed. No office snapshot was available. Measure both sides on the actual machine, including missing, unknown and ineligible rows.

Considered increasing quiet feed weights alone, enforcing a distance cutoff alone, and hand-labeling the entire catalog. The first still allows wrong matches, the second leaves depleted pools and stale tags, and the third depends on repeated manual work.

Decision before coding

- Apply one eligibility rule before ranking in planning and rendering. Require valid same-family tags, bounded energy and distance, with the existing tighter 0.25 extended rule. Quiet energy ceiling 0.60, intense floor 0.55, standard distance at most 0.40 (including 0.20 for a sibling mood). No cross-family fallback, even for pins. F1 checks the actual transcript at render time. Save blocked decisions for Review.
- Classify approved words without editing them, use conservative quiet cues against false defiance, and show provenance. Re-measure legacy songs at the cut with versioned caching. Use measured intensity as a veto and treat source labels as hints. Require replay or independently cross-checked viral timestamps for imported songs. Do not promote energy peaks to viral evidence.
- Balance by usable tags on Windows, targeting 10 quiet and 10 intense locally and a split weekly budget. Add published-track discovery beyond the single phonk article, keep per-source outcomes and report any shortfall. Preserve the creator gates, standard durations, existing rotation and separate server rendering. Verify with fixtures here and use approved texts and real songs for the five production-media proofs after office sync.

## 1 December follow-up — samples, posting and reading time

Allow approvals during bank building regardless of creator share. Six P/L/F4 samples require six distinct approved creators. Fifteen approved creators and a maximum 20% share apply when reserving the daily batch and posting. Previous share rules for approval clicks and sample gates are superseded.

Twenty to twenty-five seconds is standard. Above 25 seconds, editorial approval represents the operator’s judgment of the writing, and the matched song must score within 0.25 on the existing mood and energy distance. Above 35 seconds, require the per-text long approval. Pending-candidate scores order Review only. Gemini judges the supplied words without rewriting them. A local fallback remains visible during scoring and on failure.

Use YouTube-first acquisition on the office PC. Anonymous Instagram is best effort. Save failures and continue without credentials. A combined extractor login/rate-limit error is reported as ambiguous because it does not establish which condition applied.

## Historical 1 December creator and sample gates

Keep individual text approval local. The office batch requires 15 approved creators and a maximum 20% share. Inspect exact text IDs, approved natural splits and recent creators together before rendering. Seed pages are discovery leads only. Bootstrap approvals one per creator. At 60 approvals retain the earlier 15% addition limit. Recheck approval before encoding the reserved text. A pinned Instagram post contributes a candidate only after reading the original on the Windows PC. Keep fetched text out of Git. List discovery evidence in research/creator-discovery.md. Keep Meta dry-run enabled.


## Reflective creator reels, 26 November 2026

P, L and F4 use verbatim text from already-posted reflective creator reels. Keep the literary catalog for historical records and deduplication. Generated text is excluded. Retain handle and source URL internally and omit on-screen attribution. Use everyday English with a setup, contradiction and ironic payoff that reads clearly the first time. Submit harvested rows for Manas to approve before activation.

At 60 or more active rows, each creator may supply at most 15%. Five consecutive reels must have distinct creators. Source P paragraphs have 2–5 sentences and 35–115 words. Fit the full paragraph within safe margins and hold it for reading. Use only source-supported L and natural F4 reveals. Match mood across text, music and footage. Exclude the last ten clips and five songs.

- Repo is the sole build handoff. No reuse of other project code. Push completed, tested units to main.
- Keep working in the same turn across completed units. Test, update PROGRESS.md, commit, push and begin the next unblocked unit. End only at the usage limit, when all remaining work is blocked on NEEDS_MANAS.md, or when the build is done.
- On 26 November 2026 the hourly **Continue the Resolve build** follow-up was enabled in the current build conversation. First scheduled follow-up is 12:17 IST. The previous conversation’s schedule is paused. Prompt: “Continue the Resolve build. Read PROGRESS.md, pick the first unblocked open item and keep working. Do not end your turn while unblocked work exists and usage remains. No partial-status replies.” Manage it in ChatGPT Scheduled.
- Default audience: English-speaking recreational lifters building consistent strength-training habits. Training footage, specific gym hooks and actionable short cues fit a faceless format. Competitor sampling in M0 must validate reach and format assumptions. Keep the default configurable.
- Keep deployment packaging and resource limits undecided. Design for headless Linux and make configuration transport-independent.
- Start with Python 3.11+ and standard-library runtime configuration and tests. This keeps the first scaffold runnable on headless Ubuntu without package or deployment choices.

## Fixed build contract

English, international, faceless. Free/open-source tooling and no paid services. AnalyticsDashboard AWS Lightsail is ground truth for network tests. Never commit secrets, media or caches. Commit .env.example only. No yt-dlp. Download from public direct-download websites and public online conversion websites, using plain HTTP requests where allowed and standard headless Chrome with Selenium or Playwright where necessary. Never solve or bypass bot checks. Treat downloads as untrusted, isolate them, accept only audio/video, verify with ffprobe and never execute downloaded content. Keep a configurable registry with 10+ candidates per kind and automatic rotation/health ranking. Add a provider with an entry and a small adapter.

Source tracks from public Spotify playlist pages (no Spotify API) and public articles, using HTTP or a browser as needed. Rank deduped tracks by recency and frequency. Source trending speeches, movie scenes, sports and podcasts for video. For both libraries, try YouTube Most replayed, then public Instagram/TikTok sound or similar pages, then Gemini only with verified free Search grounding, then audio chorus/energy detection. Reject social/Gemini timestamps that do not match a chorus, drop or audio energy peak. Record timestamp method. Reject wrong song versions beyond a 3-second duration difference. Refresh both libraries weekly by default, configurable to monthly. Track performance and mute history per asset and feed into ranking.

F1 mixes intact speech and ducked viral music with word-highlight captions. F2 uses footage, on-screen quote and music without voice. F3 uses footage, TTS and music with word-highlight captions. F4 runs alongside these only if M0 supports it. Use real word timestamps from the clean speech, large heavy hook text, and sentence-complete endings. Standard reels 1080×1920, 9:16, 20–25 seconds. Go longer only when both media segments justify it. Bake audio into each reel. User accepts platform muting, takedowns and strikes.

Two reels per day, configurable slots and format weights. Telegram Approve, Reject, Regenerate and Muted. Approval-only week one, explicit auto switch thereafter. Never post without Telegram approval while in approval mode. Instagram and Facebook via a separate new Meta app and dry-run mode. YouTube stays an adapter slot. Infer possible mute from view collapse relative to format baseline, and keep the manual mute signal distinct. Dashboard must work with runner on and off. See milestone criteria for its controls.

For user-only work, document the exact machine and single-line non-interactive commands in NEEDS_MANAS.md. Wrap long-running commands in screen. Provide placeholders for secrets and continue unrelated work.
- Treat smoke results as their own report scope. Record sizes, hashes and media metadata while deleting temporary downloads, so proof can travel in Git without media. Use three-second RMS windows only as a baseline for the energy fallback.

## M0 measurement decisions

- Use a fixed publisher-backed transport benchmark so version drift and changed durations can be measured. Keep publisher direct controls separate from independent converter counts and treat blocked/skipped rows as zero successes against the full denominator.
- Keep the probe encapsulated in one script with a checked-in corpus. Use Playwright only for public user-facing forms and explicit public timestamp links. Capture status and bounded FFmpeg metadata without browser profiles, response bodies, generated URLs or downloaded files in the report.

- Stage B's gate counts only the public motivation corpus. Keep publisher tracks and open films as a separately reported control group.
- Before Stage B, build site-agnostic M2 registry, adapter contract, rotation and media validation. Keep M2 unchecked and site availability unknown until real evidence supports promotion.

## AnalyticsDashboard Chromium sandbox

- Manas confirmed Chromium preflight passed on Ubuntu 24 after an AppArmor fix for `No usable sandbox`. Unprivileged user namespace restrictions caused the failure. The host uses `/etc/apparmor.d/playwright-chromium` with ABI 4.0, attachment `/home/ubuntu/.cache/ms-playwright/chromium*/**/chrome*`, `flags=(unconfined)`, and a `userns,` rule, loaded with `apparmor_parser -r`.
- M13 deployment must install or verify that narrowly scoped profile and reload it when changed. The health check must verify the profile is loaded and perform a Chromium launch as the runtime user with sandboxing enabled. Never fall back to `--no-sandbox`.
- While the server probe runs, site-independent M2 and M3–M7 groundwork is authorized. Continue to require the applicable live evidence for milestone completion.

## Speech synthesis

- Prefer Piper with the local Lessac model provisionally. In the three-engine comparison, Whisper recovered all scripted words from both Piper and Flite, but Piper preserved more sentence breaks. eSpeak NG changed one word in Whisper's output. This is a cadence and intelligibility proxy. The blind listening comparison and Lightsail runtime remain open.

## Performance measurement

- Compare 24-hour view snapshots. Infer a possible mute only below 20% of the same-format median with at least five other measured, unreported peers and a median of at least 100 views. Store Telegram mute reports as a distinct signal. Use the combined signal as a smoothed asset penalty and a loss for the format selector.

## 22 November 2026 architecture change

- Manas moved all media acquisition to a designated Windows PC on a residential connection after diagnostic 04 verified zero on all nine Lightsail routes. The updated M0 gate uses the residential PC report. Windows runs yt-dlp as primary and converters on ordinary failure. Challenges halt probing that source. AnalyticsDashboard only imports media from the PC and runs render, review, posting and measurement.
- Weekly Windows Task Scheduler and a manual CLI share the refresh command. Uploads use the existing Lightsail key and require a verified SSH host key. A unique ready filename, a SHA-256 manifest and server-side ffprobe validation protect import. Send a Telegram alert after nine days without a new verified bundle and retain the existing library.
- Training footage is required for production video. F1 uses separately acquired speech audio from speeches, film or podcasts. Gym phonk and gym edits lead song selection. The dashboard marks placeholder/test reels and publishing requires verified production provenance.
- Kokoro-82M and Piper medium form the new audition set. Manas chooses the production voice. Engine, local model paths and the voice identifier are deployment configuration.

- Windows weekly acquisition now builds its own catalog. Public feed inputs and batch limits are configurable, existing library identities come from a server-side inventory, and a local CLIP majority vote screens candidate footage. The editorial decision remains approval of the finished reel. A catalog is optional for prioritized pins.

- Generated on-screen text is separate from the social caption. Gemini 2.5 Flash is preferred, and 512 validated lines cover quota gaps without repeating in a 100-reel window. An edit creates a new preview ID so a stale Telegram approval cannot approve revised text.
- Default caption treatment is Anton. Bebas Neue and Montserrat Black are selectable. FFmpeg burns the vendored OFL fonts, and librosa aligns F2 transitions within a bounded window near the intended pacing.

- F1 uses a separate audio source, full-source transcription, and sentence-bounded 20–35 second passage selection. Mood compatibility and audio energy rank songs. F4 enters the rotation as an experiment with a conservative prior. F3 defaults to Kokoro am_michael for a deeper male read.

## Poetic editorial direction, 24 November 2026

Manas retired F2 and F3 from Auto. Both retain weight zero and manual legacy tooling. Kokoro is optional. P holds one reflective paragraph, L one line, and F1 carries real speech over training footage. F4 tests a two-part paradox: the first observation invites a reading that the second quietly overturns at a musical transition. This isolates the effect of delayed resolution against L's immediate reading. Start F4 at a low weight. Use original sentence-case writing, quiet captions, text-led music and footage selection, and retain the selection reasoning in Review.
