# Needs Manas

## 1 December — Windows office PC, six Review samples

Run from the existing Resolve clone in one PowerShell session. Use the existing dashboard password and .env. The PC needs Git, Python 3.11, FFmpeg, ffprobe and Deno 2.3+. Leave the original seed and candidate files under state/genre_quotes. Keep the previous dashboard state so approvals, media and render history survive. Close the previous dashboard process before starting the updated one. Keep its runner stopped during sampling.

1. Pull main and set the shared paths.

```powershell
$ErrorActionPreference='Stop'; $env:GIT_TERMINAL_PROMPT='0'; if ((git branch --show-current) -ne 'main') { throw 'Open the main checkout' }; git pull --ff-only origin main; if ($LASTEXITCODE) { throw 'Pull failed' }; $r=Join-Path $env:LOCALAPPDATA Resolve; $py="$r\venv\Scripts\python.exe"; $ocr="$r\ocr\Scripts\python.exe"; $state="$r\dashboard"; $env:META_DRY_RUN='true'; $env:PYTHONIOENCODING='utf-8'; $env:HF_HOME="$r\models"
```

2. Install both environments.

```powershell
py -3.11 -m venv "$r\venv"; if ($LASTEXITCODE) { throw 'Main venv failed' }; & $py -m pip --no-input install -r requirements-pc.txt; if ($LASTEXITCODE) { throw 'Main install failed' }
py -3.11 -m venv "$r\ocr"; if ($LASTEXITCODE) { throw 'OCR venv failed' }; & $ocr -m pip --no-input install -r requirements-harvest.txt; if ($LASTEXITCODE) { throw 'OCR install failed' }
```

3. Build and import into the same dashboard used below. Record verified clips / 30 and songs / 20. A shortfall leaves successful imports in place. Inspect library.discovery.json for the failed sources before rerunning this line.

```powershell
& $py -m tools.pc_acquisition local --state $state --output "$r\library.zip"; if ($LASTEXITCODE) { throw 'Library incomplete. Inspect library.discovery.json and inventory counts.' }
```

4. Run the harvester in the foreground through its final report. Record per-creator yields including zeros. It resumes from the existing checkpoint. The office run processes YouTube first. Anonymous Instagram requests can hit a login wall or rate limit even for public posts. The harvester records the affected seed, continues, and retries on a later invocation. Continue to Review with the YouTube candidates. No Instagram session is required. Inspect the per-creator reasons in the report below. GEMINI_API_KEY in .env enables vision scoring, with local OCR fallback.

```powershell
& $ocr -u -m tools.harvest_text --root $r --seeds tools/harvest_seeds.json --posts tools/harvest_posts.json --per-creator 8 | Tee-Object -FilePath "$r\harvest.log"; if ($LASTEXITCODE) { throw 'Text harvest failed' }
```

Read the finished run report from the same session.

```powershell
Get-Content -Raw (Join-Path $r 'harvest-report.json')
```

5. Start Review in a separate process, then sign in. Under Creator text Review, inspect the highest-ranked pending candidates first. Each shows an estimate, a score and a reason. Gemini runs in the background when configured; refresh Review to see the results. Approve two P, two L and two F4 from six distinct creators. Check both F4 beats and each source. Standard samples run 20–25 seconds. Above 25 seconds, approve only writing worth the extra reading time; the renderer requires a close music match. Above 35 seconds, use **Approve this text as long** to authorize that individual text. Sample readiness and production progress are separate panels. Daily rendering and posting require 15 approved creators with each share at or below 20%. Leave Meta dry-run enabled. For a separate F1 sample batch, import speech sources from different speakers and include the speaker or creator in each manifest. The six text samples require no speech source.

```powershell
if (Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue) { throw 'Close the existing dashboard before restarting' }; $dash=Start-Process -PassThru -FilePath $py -ArgumentList ('-m resolve_pipeline.dashboard research/m0_server_results.json --zone Asia/Kolkata --state "'+$state+'"') -WorkingDirectory (Get-Location).Path; for ($n=0;$n -lt 60;$n++) { if ($dash.HasExited) { throw 'Dashboard exited' }; if (Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue) { break }; Start-Sleep -Seconds 1 }; if ($n -eq 60) { throw 'Dashboard startup timed out' }; Start-Process 'http://127.0.0.1:8765/review'
```

6. After manual approvals, render the six local samples. Record the six IDs and refresh Review. A failed readiness check exits before the first row.

```powershell
& $py -m tools.render_format_samples --state $state --formats P L F4; if ($LASTEXITCODE) { throw 'Read the batch diagnostics above' }
```

## Office PC speech preview

For two current F1 previews use the office PC's actual training footage, song, speech and local Whisper model. From the Resolve checkout on the **Windows office PC**, set the three local media paths in the environment and run the following PowerShell line. The command reads the Whisper model path and optional Gemini key from your existing .env.

```powershell
.venv\Scripts\python.exe -m tools.render_format_samples --state state/dashboard --video "$env:RESOLVE_SAMPLE_VIDEO" --song "$env:RESOLVE_SAMPLE_SONG" --speech "$env:RESOLVE_SAMPLE_SPEECH" --formats F1
```

## Later

- **Telegram (M8):** create a separate bot in BotFather and put TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID and TELEGRAM_REVIEWER_ID in the server's ignored .env.
- **Meta (M9):** create a dedicated Resolve app, connect the Instagram professional account to the Facebook Page, then put META_ACCESS_TOKEN, META_IG_USER_ID, META_PAGE_ID and META_GRAPH_VERSION in the ignored .env. Keep META_DRY_RUN=true until the first approved live test.
- **Channel name:** confirm the public name before go-live. Resolve is only the repo name.
- **Old server probe runner:** it is no longer in the repo. If `screen -ls` on **AnalyticsDashboard Lightsail** still shows `resolve-runner`, stop it with `screen -S resolve-runner -X quit` and delete its GitHub token.
