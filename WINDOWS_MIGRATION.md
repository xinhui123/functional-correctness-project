# Move BuildArena to another Windows laptop

Prepared 17 November 2026. This is an archival and setup guide, not a completed migration. No experiments or paid API calls were launched during preparation.

## Preferred transfer: one research ZIP through Google Drive

User preference: ZIP the **outer** `C:\Users\dujw\Desktop\functional_correctness_project\research` folder and upload/download manually through Google Drive. The external-drive procedure below is an alternative.

`tools\zip_windows_migration.py` creates a single ZIP whose top folder is `research`. It preserves the outer folder, including its nested `research` project, hidden/ignored files, environments and results. To retain the original full migration scope, it also puts game/chat files and external meeting sources under `research/_migration_external` **inside the ZIP**. It does not move or stage those files in the original source tree. ZIP64 supports large archives and files; compression level one favors packaging speed. Symbolic links and directory junctions are skipped and listed in the archive receipt; their targets are not claimed backed up.

Preview from the current laptop, with Codex still open:

```powershell
& 'C:\Users\dujw\Desktop\functional_correctness_project\research\research\baseline\BuildArena\.venv\Scripts\python.exe' -u -X utf8 'C:\Users\dujw\Desktop\functional_correctness_project\research\research\tools\zip_windows_migration.py' --output "$env:USERPROFILE\Desktop\research_migration_20261117.zip"
```

Then finish active experiment requests, close their runners, **fully quit Codex and Besiege**, open ordinary Windows PowerShell from Start, and create the archive:

```powershell
& 'C:\Users\dujw\Desktop\functional_correctness_project\research\research\baseline\BuildArena\.venv\Scripts\python.exe' -u -X utf8 'C:\Users\dujw\Desktop\functional_correctness_project\research\research\tools\zip_windows_migration.py' --output "$env:USERPROFILE\Desktop\research_migration_20261117.zip" --create
```

Creation refuses missing expected sources, a ZIP inside a source folder, an existing output, detected app/runners and files changed during copying. Keep enough free local space for the ZIP. Progress and a final SHA-256 checksum are printed. It writes `research_migration_20261117.zip` and `research_migration_20261117.zip.sha256` on Desktop. Interrupted files end in `.partial`; do not upload them as completed backups. Do not restart apps or source-file writers while packaging. No upload is automated.

Upload **both completed files** to your own private Google Drive, then download both on the new laptop. This archive includes API keys and Codex credentials/history, and ordinary ZIP compression is **not encryption**. Do not make its Drive link public or share it with other people. Use a separately encrypted archive if the transfer requires stronger protection; this helper does not add encryption.

After download, compare:

```powershell
(Get-FileHash -LiteralPath "$env:USERPROFILE\Downloads\research_migration_20261117.zip" -Algorithm SHA256).Hash
Get-Content -LiteralPath "$env:USERPROFILE\Downloads\research_migration_20261117.zip.sha256"
```

The 64-character hashes must match (case does not matter). Keep the original until restoration works. Extract to a new working location with a ZIP64-capable extractor; if Windows extraction reports long paths, use an extractor that supports them rather than skipping those files. The extracted structure is:

```text
research/
  research/                  # actual project: code, baseline, outputs, logs...
  .asr/                      # original outer-folder files, if present
  _migration_external/
    Besiege/installation/
    Besiege/user_profile/
    Codex/home/
    Codex/app_roaming/
    MeetingSources/
    ProjectDocuments/
    MIGRATION_RECEIPT.json
```

Restore external game/chat files from that extras folder as described below. Recreate the working `.venv` and validate absolute paths/calibration; an extracted environment remains archival until rebuilt. Native chat reappearance is still not guaranteed. The readable conversation snapshot remains in the inner project's `outputs/buildarena_observer/migration/20261117` folder.

## 1. Preserve these together

| Source on this laptop | Contents / reason |
|---|---|
| `C:\Users\dujw\Desktop\functional_correctness_project` | Entire project, including nested `research\research`, source meeting documents, code, prompts, reports, experiment logs, results, API responses, screenshots, recovery receipts and ignored files. |
| `research\research\baseline\BuildArena\datacache` inside that folder | Construction databases, JSON, BSG and simulation artifacts. Copying only `code` or only `outputs` loses evidence. |
| `C:\Users\dujw\Downloads\Besiegev1.90-25333\Besiegev1.90-25333` | Complete standalone Besiege installation, Lua Scripting Mod, BuildArena Observer, SavedMachines and CustomLevels. Preserve this version for comparison. |
| `C:\Users\dujw\AppData\LocalLow\Spiderling Games` | Besiege per-user data. Windows/Unity registry graphics settings may need recreating separately. |
| `C:\Users\dujw\.codex` | Local sessions, archived sessions, thread databases/indexes, attachments, visualizations and configuration. Includes private credentials. |
| `C:\Users\dujw\AppData\Local\Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Roaming\Codex` | Additional desktop app state and exported presentation artifacts. Archival insurance; not a guaranteed portable app installation. |
| Four named meeting files in Downloads | `meeting_20261106.md`, `Transcript.md`, and both `4 Fusionopolis Way` M4A recordings. |

GitHub is useful for source version control, but is not a complete backup here: results, environments and credentials are ignored, and some game/chat files are outside the project. Use a private encrypted external SSD or other private backup destination. The backup intentionally includes `openai.local.config` and Codex authentication state; do not publish it.

## 2. Make a cold backup on the OLD laptop

First let any active experiment/request finish and exit its terminal runner. The GPT-5 campaign's saved status was `running` at inspection; that status alone does not establish whether a process is still alive. Do not start a second runner or reset its manifests. Interrupting an in-flight API request can leave an unknown charge.

The default script invocation only prints the copy plan. Replace `E:` with your connected private backup drive:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\Users\dujw\Desktop\functional_correctness_project\research\research\tools\backup_windows_migration.ps1' -BackupRoot 'E:\BuildArena_migration_20261117'
```

After reading this guide, **fully quit Codex and Besiege**. Open ordinary Windows PowerShell from the Start menu, outside Codex, and run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\Users\dujw\Desktop\functional_correctness_project\research\research\tools\backup_windows_migration.ps1' -BackupRoot 'E:\BuildArena_migration_20261117' -Execute
```

Use a new destination folder. The script copies with Robocopy `/E /XJ`, includes hidden/ignored ordinary files, checks failure exit codes and writes `receipt.json` and `robocopy.log`. It does not delete/move originals, use `/MIR`, follow directory junctions, modify manifests or run models. Directory junction targets, if any, are not included. Missing sources are listed in the receipt; inspect them. The script refuses to execute while a Codex, Besiege or Python process is visible. Close remaining runners first.

Robocopy success is a copy report, not a full SHA-256 verification. Review its summary for failures. For the project folder, a second read-only comparison after the copy can check missing/changed files by size and timestamp:

```powershell
robocopy 'C:\Users\dujw\Desktop\functional_correctness_project' 'E:\BuildArena_migration_20261117\Project\functional_correctness_project' /E /XJ /L /R:0 /W:0 /NP /NFL /NDL
```

Expect no files to copy if the source stayed unchanged. Keep the original laptop and backup until the new installation passes verification. Avoid FAT32 drives: single files can exceed its 4-GB limit.

## 3. Conversation history: preserve data and a readable fallback

This is local-host Codex thread `01a158cb-71ec-7cf1-9052-79581d61dc0a`, titled **Reproduce results with Build Arena**.

Its existing rollout is:

```text
C:\Users\dujw\.codex\sessions\2026\10\20\rollout-2026-10-20T18-11-30-01a158cb-71ec-7cf1-9052-79581d61dc0a.jsonl
```

The cold backup preserves the full `.codex` folder, including databases and their companion files, plus attachments. Do not copy only a live SQLite `.sqlite` file or only `history.jsonl`: neither is a complete snapshot of this chat. Close the app before copying so these files are consistent.

A readable snapshot has also been saved in the project:

```text
outputs\buildarena_observer\migration\20261117\conversation_snapshot.md
```

It contains 502 saved user/assistant text messages at export time, with API-key-like strings redacted. It omits tool results, embedded media and messages added after that point, including this guide's final response. It is for reading/context, not a native Codex import file. The later cold backup retains the original files and attachments.

On the new laptop, install Codex and sign in to the same account. Check whether this chat is accessible before attempting any restoration. **Automatic synchronization or native import of this local chat onto a different host has not been verified.** Official documentation describes persisted local threads and resumption, but does not establish a supported wholesale cross-laptop import here: https://learn.chatgpt.com/docs/app-server#thread-lifecycle.

Keep the old app data as an intact archive. Do not overwrite a running new Codex installation's databases, copy old login tokens over a working new sign-in, or edit host/database identifiers blindly. If the original chat does not appear, open the migrated project in a new chat and ask it to read `MIGRATION_HANDOFF.md`, this guide, the latest activity logs and the conversation snapshot. The research context and evidence remain usable independently of the original sidebar entry. Any native history restoration should be checked against the actual new app version and backed-up new app state first.

## 4. Restore the working project on the NEW laptop

Keep the backup itself unchanged. Copy its project folder to a working location, preferably retaining the original path where practical. If your new Windows profile is not `dujw`, many saved absolute paths will differ. Changing the account display name does not recreate the old profile path.

The simplest working location is your new profile's Desktop. Example, with the same backup drive letter:

```powershell
$projectFolder = Join-Path $env:USERPROFILE 'Desktop\functional_correctness_project'
robocopy 'E:\BuildArena_migration_20261117\Project\functional_correctness_project' $projectFolder /E /XJ /XD .venv /R:2 /W:2
if ($LASTEXITCODE -ge 8) { throw 'Project restore failed; inspect the Robocopy output.' }
$root = Join-Path $projectFolder 'research\research'
Set-Location $root
```

Use a new/empty working destination. This excludes `.venv` from the working restore; the complete old environment remains in the archival backup. Python virtual environments contain absolute interpreter paths, and this one points to a Codex runtime on the old laptop. Recreate it using **64-bit Python 3.12**, preferably the recorded 3.12.14 version:

```powershell
py -3.12 -m venv .\baseline\BuildArena\.venv
.\baseline\BuildArena\.venv\Scripts\python.exe -m pip install --upgrade pip
.\baseline\BuildArena\.venv\Scripts\python.exe -m pip install -r .\outputs\buildarena_observer\migration\20261117\requirements-installed.txt
.\baseline\BuildArena\.venv\Scripts\python.exe -m pip check
```

The snapshot records all 151 installed distributions. Existing baseline dependency files are `baseline\BuildArena\requirements-reproduction.txt` and `requirements-reproduction.lock.txt`. If a pinned native dependency cannot install, retain the error and resolve its Windows/Python wheel requirement before changing versions. Record any dependency deviation. No local model GPU setup is required for the existing API-based generation workflow.

Your private key configuration is `openai.local.config`; its example is `openai.local.config.example`. Check that the private file is present locally and remains ignored. Re-enter/reconnect keys privately if necessary; never paste them into the new chat. A different Windows account does not automatically inherit environment variables.

## 5. Restore Besiege and validate paths before any paid run

Copy `Besiege\installation` from the backup to your chosen game folder. Restore the backed-up `Besiege\user_profile` under the new profile's `AppData\LocalLow\Spiderling Games`, preserving any new profile separately first. Launch the same standalone game version and verify that Lua Scripting and BuildArena Observer are enabled, saved machines exist and the custom levels are available.

The old game path is hard-coded in several wrappers/adapters, including `code\scripts\adaptive_game.py` and `code\scripts\install_buildarena_observer.ps1`, and upstream simulation configuration. Existing campaigns also contain absolute paths to child runs, source evidence and prepared files, plus source hashes. **Do not globally replace paths in historical JSON or disable hash verification.** Completed runs should remain immutable archives. If paths differ, prepare an audited relocation/configuration change on the working copy before resuming an existing campaign. Even with matching paths, verify every required dependency and game path first.

The old UI calibration was 1707 × 1067. Recheck fullscreen resolution, Windows scaling and every calibrated click location on the new laptop. Copying files does not calibrate a new screen. Start in Level Editor with physics stopped, Lua panel hidden, editor side panel closed, speed 100%, free build enabled where needed and no dialogs. Rebuild/reinstall Observer only if necessary, after configuring its game path; its source and installation script are preserved.

Validation order:

1. Open the source, results tables, PPTX and several saved before/after/during images; confirm raw telemetry and CSV files exist.
2. Recreate Python and run `pip check`; inspect the recorded environment snapshot.
3. Verify original compiler/assets, custom level loading, Lua and Observer bridge. Recalibrate focus/clicks if necessary.
4. Run one **physics-only** test using a saved candidate after relocation checks. Confirm complete telemetry and screenshots. No API spend is needed for this step.
5. Optionally run `code\scripts\test_gpt5_hello.py` from the recreated environment. This makes one **paid** API request and prints its allowance first.
6. Only then resume an audited existing campaign or prepare a separately authorized new run. Keep unknown-cost interrupted attempts visible; do not create a new paid Plan to bypass them.

## 6. Prepared files

- `MIGRATION_HANDOFF.md`: project state and context for a new assistant.
- `tools\backup_windows_migration.ps1`: plan by default; explicit cold-copy execution.
- `outputs\buildarena_observer\migration\20261117\environment_and_campaigns.json`: environment, thread ID, original paths and per-design saved state at preparation time.
- `outputs\buildarena_observer\migration\20261117\requirements-installed.txt`: exact installed package versions.
- `outputs\buildarena_observer\migration\20261117\conversation_snapshot.md`: readable redacted text snapshot, not an import format.
