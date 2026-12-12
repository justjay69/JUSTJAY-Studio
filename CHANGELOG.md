# v0.7.3 Alpha — Creative settings and reference compatibility

- Simplified Kinovi model settings with automatic reference URLs and optional seed controls.
- Model-specific duration dropdowns; a Studio-wide duration preference starts at 10 seconds and persists across providers and restarts. Unsupported values fall back without changing the preference.
- Prefer 9:16, lowest advertised resolution and enabled audio where supported.
- Video and audio reference thumbnails show source duration without changing output duration. Audio duration was confirmed visible in the maintainer's offline Windows documentation captures.
- Automatically select HappyWan combined-route mode from reference roles.
- Save Project and Load Project labels and shared Projects folder.
- MartLLM supports reference_video_urls and related field aliases; refresh live model schema before video-reference quotes and invalidate older schema caches.
- Preserve the Windows media backend and existing spending protections; no new dependencies.
- 60 offline tests passed on the cumulative test package. Maintainer confirmed the final MartLLM fix worked locally; comprehensive live model coverage is not certified.

---

# v0.7.2 Alpha — Media backend and UI stability

- Default to Windows Media Foundation on Windows; provide manual FFmpeg and FFmpeg software-decoding launchers.
- Show loading, buffering and playback errors in the preview.
- Preserve original generated media without transcoding.
- Maintainer reports improved playback in Windows testing; broad compatibility is not certified.
- No new dependencies or provider changes.

# v0.7.1 Alpha — UI stability

- Correct unwanted I-beam cursor behavior outside text fields.
- Add Clear Prompt next to Expand Prompt, with undo support.
- Timestamp technical logs and suppress repeated generation statuses within each job.
- Preserve existing references, settings and provider functionality.

# v0.7.0 Alpha — Kinovi integration

- Add Kinovi as the third provider, with live model discovery, credit validation, job polling and downloads.
- Retain MartLLM and Vivix workflows.

---

# v0.6.9 Alpha — JUSTJAY Studio

- Retired the Lite designation in the application window title and current documentation.
- Existing installation directory, credential service names, settings, dependencies and generation behavior remain unchanged.
- Existing illustrated guides are retained as historical references; screenshots and embedded guide branding have not been regenerated.
- No Windows GUI or live API test performed for this branding update.

---

# Earlier release notes (historical)

# v0.6.8 Alpha — viewport-safe layout

Generation controls remain outside the scrollable workspace. Model settings remain below the prompt pane. Scrollbars appear only when content cannot fit. Restores compact reference thumbnails after Classic removal.

# v0.6.3 Alpha — no outer workspace scrolling

The prompt editor expands into available space and scrolls internally. Model settings remain below it. Filters and filename controls remain collapsible in Modern mode.

# v0.6.2 Alpha — pinned model settings

Model settings now sit outside the scrollable creative workspace in both layouts. Existing spending and generation controls remain fixed below. No new dependencies.

## v0.5.1 — Local Vivix cost estimates
Live estimated credits and USD; Vivix rates button edits local promotional rates. Estimates are saved with new jobs, separate from confirmed charges. No live billing verification.

## v0.5.0 — Vivix direct generation (initial integration)

Select Vivix AI at the top, then API key to store your separate Vivix key. Select W1.2, Auto, Fast or Ultra Fast. Enter a prompt; optionally add up to eight JPEG/PNG/WebP reference images using Reference role. Choose duration, aspect ratio, resolution, enhancement and optional seed. Generate confirms a paid direct request without MartLLM validation. Output and manifest are saved in the usual output folder. Resume uses the saved provider and job ID. Switch to MartLLM for normal spending protection. Unsupported video/audio/keyframe references must be removed before Vivix generation. No automatic paid retries. Test connection and live Vivix balance are not included. API adapter tested with mocked responses; live API and Windows GUI not tested.

## v0.4.13 — Compact audio and common settings

Short audio labels with explanatory tooltips; unchanged request values. Common settings ordered aspect, duration, resolution, audio. Existing adaptive grid retained.

## v0.4.12 — Model settings height correction

Reserve explicit height for every settings row, show newly added controls, and invalidate the parent scroll layout.

## v0.4.11 — Scrollable model settings fix

Reserve the full height of wrapped settings rows and propagate the workspace minimum size to the scroll area. Keep the larger prompt editor. Windows GUI verification required.

## v0.4.10 — Larger prompt editor

Prompt editor minimum height is 250 logical pixels, with no maximum height. Extra workspace height goes to the prompt instead of a spacer below model settings. Expand prompt remains available.

## v0.4.9 — Adaptive model settings

Compact labeled controls wrap according to workspace width. Removed blank settings row.

## v0.4.8 — Compact model settings

Short dropdowns and numeric controls are limited to 180 px; audio/boolean controls use 280 px. JSON fields remain expandable.

## v0.4.7 — Dedicated fullscreen player

Borderless fullscreen dialog, aspect-fit media, shared playback state, auto-hide controls, Esc/F11 exit and replay at end. Windows playback testing required.

## v0.4.1 — Mixed first-frame and reference images

First and last frame roles are mapped independently from ordinary references. Array limits apply only to ordinary references. Unsupported and duplicate frame assignments have specific errors. Mixed combinations still require live provider validation. No new dependencies.

## v0.4.0 — Image upload optimization

Run Install.bat once to add Pillow to the existing environment (Start.bat also checks). Auto-optimize images is enabled by default. Large images are archived unchanged and optimized during live validation, in a worker thread. Upload copies are cached under Cache/Optimized; this folder may be cleared while Studio is closed. The existing 10 MB image and 50 MB other-media limits remain; no verified model-specific byte limits are available. Transparency is preserved; oversized animated images require manual preparation. Disable the checkbox to reject oversized images instead.

## v0.3.9 — Media library cleanup

Delete selected moves archived assets into Trash without moving files or breaking saved links. Restore from Trash retains the original category and hidden state. Empty Trash permanently removes managed copies only, with confirmation and a best-effort dependency scan of Projects and the current output folder. Active references and running generations block permanent cleanup. Delete key and right-click supported. Library media sizes exclude thumbnail cache and metadata. Reimporting identical media restores it from Trash.

## v0.3.8 — Unified asset editor and category sidebar
Edit name, category, description and favorite in one dialog. Category counts, custom categories, bulk categorization, media filters and remembered layout. Existing media and JSON links are preserved.

## v0.3.7 — Video thumbnails

Media Library creates local cached video frames asynchronously using Qt Multimedia. Existing videos are processed when visible. Right-click Preview or Regenerate thumbnail (alternate frame at 35%). Cache: Library/Thumbnails. Unsupported codecs retain a play icon. No API calls or new dependencies.

## v0.3.6 — Media Library hotfix

Fix the toolbar Media library action opening in replacement mode due to Qt clicked(bool). Explicit Relink indices remain supported. No pricing or API changes.

## v0.3.5 — Visual polish

Purple enabled buttons, muted disabled states, lavender section headings, dark scrollbars and popup styling. Preview buttons start disabled until media is loaded; playback is disabled for still images. Existing generation and spending logic unchanged.

## v0.3.4 — Automatic spending protection

Automatic mode defaults to 10% above the live validated maximum. Set an optional absolute USD ceiling or switch to fixed-dollar mode. Preferences persist. Initial validation is non-billable and uses the ceiling (or $10,000 validation-only limit); paid submission requires confirmation and uses only the calculated authorized maximum. Final validation must remain within that frozen maximum. Changing spending controls requires fresh validation. Existing projects do not override current spending preferences.

# JUSTJAY Studio Lite — v0.2.9
Windows desktop Python app. No database, local GPU, browser or ComfyUI.

1. Install.bat detects Python 3.11/3.12 and offers to install Python 3.12 via Winget if missing. If automatic setup fails, install Python manually from python.org.
2. Extract the entire ZIP into a writable folder. Double-click Install.bat; subsequent launches use Start.bat.
3. Click API key and enter your MartLLM key locally. Windows Credential Manager stores it. Alternatively set MARTLLM_API_KEY in your environment.
4. IMPORTANT: In MartLLM Dashboard > API keys, set the key's routing to Lowest price. Media seller routing is controlled by the key, not per request.
5. Choose a model, add references, paste prompt, choose options, set maximum spend, Get live quote. This uploads reference files to MartLLM (retained by provider for 24 hours) and requests pricing without generation charges. Generate requires confirmation and uses quote ID plus max_cost.
6. Output media and JSON manifests are saved to Output or your chosen folder. Use Resume job on a manifest with a recorded remote job ID if polling/download fails. Never blindly resubmit after a network failure; check dashboard first.

Preview limitations: Python syntax checked only, no authenticated API or Windows GUI test. Live schema variations and OMNI combinations need real-account testing. Reference tags are inserted literally; their interpretation depends on model. Only published schema fields are mapped; unsupported or unknown combinations may be refused. Server quote is final validation for media duration/dimensions and pricing. Local checks cover extension and file size, not all codec/duration constraints. One active operation at a time; no cancellation or background queue yet. Pricing may vary with key routing; maximum quote must fit the configured budget. No automatic conversion or trimming. Actual cost can be pending; resume job later to refresh. No paid request made during development.

Docs: https://martllm.com/docs/media

## v0.1.2
Model settings now expand naturally inside the scrollable left pane. Quote and Generate remain outside the scroll area. Installer retains automatic Python bootstrap and reuses existing dependencies when healthy.


v0.1.3: Editable USD budget, use quoted price, refresh balance, budget and balance warnings. Extract directly into existing application folder.

## v0.1.5
Media and mode filters, search, favorites, recent models, advertised rate sorting by billing unit, readable errors with technical details. Audio references remain supported; standalone audio generation is not enabled. Mode labels are inferred from model IDs; actual capabilities remain schema-driven.

## v0.1.5
Compare prices opens a searchable catalog table with billing-unit filters and duration estimates. Rates are advertised, not live quotes. Audio generation remains unavailable.

## v0.1.9
Pricing diagnostics: shows estimate, quoted maximum and user budget separately; logs submitted max_cost and quote ID; saves quote and submission errors in local manifest. Existing code already preserves manual budget during quote refresh. No automatic retry or budget increase. Quote ID remains mandatory; server-side pricing behavior is not verified.


## v0.1.9 pricing
Uses documented endpoint validation (`validate: true`) instead of binding a locked quote ID. Paid requests retain explicit max_cost. A second free validation checks the ceiling before submission and stops if it rises above the displayed maximum or authorized budget. No automatic retries. Prices are not locked; the server may reject a changed price. Live Windows/API testing required. See https://martllm.com/docs/media.

## v0.1.9
Unified adaptive preview, playback controls, collapsible log and playback error reporting. If video is black, try Start-Software.bat to disable hardware decoding.

## v0.1.9
Background workers no longer disable the entire window. One paid job at a time; edits affect the next request. Stop waiting interrupts polling, not the remote job. Resume from the saved JSON manifest. Windows runtime testing pending.

## v0.2.0
Type @ in the prompt to choose loaded references. Filter by typing a prefix, select with mouse or keyboard, or double-click the reference list. Missing numbered media tags trigger a warning before validation. Removing references can renumber tags; review existing prompts after removing files. Windows GUI testing pending.

## v0.2.1
Live prompt reference highlighting: purple image, blue video, green audio, red missing tags. Formatting is visual only; API prompt remains plain text.

## v0.2.2
Expand prompt opens a resizable, maximizable editor with reference autocomplete, highlighting and live character count. Apply prompt commits changes; Cancel or closing the dialog discards them. Existing generation logic unchanged.

## v0.2.3
Reference picker uses an editor-local overlay in both main and expanded editors; case-insensitive matching and keyboard/mouse selection.

## v0.2.4 Creative Workspace
Imported references are copied into Library and deduplicated by SHA-256. Media library supports search, categories, favorites, editing names and descriptions, and reuse. Save project and Load JSON restore prompts, reference order and roles, and compatible model settings. Current spending limit is deliberately retained; fresh validation is required. Legacy manifests may lack roles. History lists manifests in the current output folder, recorded costs and output preview. No database. Back up Library, Projects and Output together. Managed copies are retained to avoid breaking projects. Video/audio library entries use file icons. Windows GUI testing required.

## v0.2.5 Creation recall
Open creation accepts a media file or JSON. Drag a single generated output into Studio to choose restore, reference, preview or library save. Unmatched ordinary dropped media is added as a reference as before. History has output filenames and Output actions, including selection of multiple outputs. Matching uses recorded output paths, with a same-folder relocation fallback; ambiguous matches are not restored automatically. No generation is submitted by these actions.

## v0.2.7 Model intelligence completion
Audio filters in model browser and price comparison distinguish advertised support from unknown; unknown does not mean unsupported. Resolution selector compares advertised rates only, with missing rates left blank. Model Info includes pricing, raw schema, current settings and last prepared generation request (redacted). Audio preferences persist per model. Individual schemas persist for 24 hours; cached capabilities may be stale, and live endpoint validation remains required. Non-media array/object parameters accept JSON and are checked against the published schema before submission. Qt track metadata reports available resolution, frame rate, codecs and missing requested audio; metadata availability depends on the backend. Logs redact common credentials and media URLs but are not a guarantee against all sensitive provider error content. Existing local manifests retain original generation settings for restoration. No new dependencies. Windows GUI and live API tests pending.

## v0.2.9
Model boolean settings now use full-width, color-coded ON/OFF dropdowns with explicit audio labels. Existing saved boolean values and request serialization are retained.

## v0.2.9
Optional creation name, filename template ({name}, {model}, {date}), numbered outputs and optional date folders. New recovery manifests are stored in Output/Jobs/Pending, Failed or Interrupted; completed media and one matching JSON are stored together. History searches nested folders and creation names; Rename and Save As operate on media plus JSON. Older files are not migrated. Resume job can browse old output folders. No automatic resubmission. Rename may fail if files are locked; Save As is non-destructive. Existing references to renamed output paths in other projects may need updating.

## v0.3.1 Resource management
References are archived immediately on add and when restoring older projects. New resources are Uncategorized, with recent and hidden filters, editable names, larger thumbnails, list/grid views and preview. Hide is non-destructive: managed bytes and IDs remain available to JSON recall. Generated media is copied to the library on successful completion; this uses additional disk space but survives output renames/deletion. Existing resources and output files are not migrated automatically. Video/audio use generic icons. Windows GUI/API testing pending.

## v0.3.2 Library integration
- Add from library in OMNI References.
- Relink supports local files or a type-filtered library picker; preserves slot and role.
- Dark selected-row styling. Existing library names appear in reference rows.

## v0.3.3 Audio compatibility
Optional audio controls now offer AUTO (omit parameter), ON (true), OFF (false). Existing per-model selections are retained; new Gemini Omni Flash selections default to AUTO, other models retain prior defaults. AUTO is saved as null in project settings, but omitted from API requests. Older projects without an audio field restore AUTO when available. OFF is a request, not a guarantee of silent output. Compare audio quotes tests all three modes independently, without paid generation. Model Info API Request now includes the latest prepared validation request, even if rejected. Existing Qt media inspection remains unchanged. No new dependencies.

## v0.4.2
Optional audio defaults to AUTO for new model preferences; existing saved preferences remain. HTTP 400 validation errors include relevant audio and combined-image-limit troubleshooting hints. Reference mapping counts are logged without media contents. No automatic request retry or reference removal.

## v0.4.3 — Local downloads
Preview: Download / Save As. Library: Download selected and right-click Download / Save As, including multiple selections. History: Download and right-click export, with optional original generation JSON. Remembers export folder, uses asset names, retains original extensions and bytes, asks before replacing files. No API calls or new dependencies. Individual thumbnail overlay buttons are not included; use selection or right-click instead. Python compilation and local copy tests passed; Windows GUI testing pending.

## v0.4.4 — Hidden models
Hide or restore the selected model, manage multiple models with search, and show hidden models on demand. Hidden IDs persist in settings.json. Price comparison excludes hidden models by default. Restoring a project with a hidden model enables Show hidden without removing its hidden status.

## v0.4.5 — Layout fix
Wider draggable splitter; reference and preview controls arranged in multiple rows to reduce minimum widths.

## v0.4.6 — Compact spending ceiling

The optional USD ceiling is 180 logical pixels wide; unused row space remains empty. Spending logic and splitter behavior are unchanged.


## Offline documentation
Open User guide in Studio or run Open-User-Guide.bat. Both PDF guides and the interactive HTML guide are included in Docs/. Existing installations can extract this package over the existing folder and run Start.bat.
JUSTJAY Studio Lite v0.5.2 — Continuation update

Continue Video is beneath the preview. Select an existing video, then choose:
Economy: extracts the final PNG and replaces references with a First frame role.
Premium: extracts the selected ending duration (default 3 seconds), retaining ordinary image references if selected. Existing audio/video references are replaced.
The optional continuity instructions replace the prompt with a template for the next scene. Uncheck to retain your prompt. Generation is never submitted automatically.

Vivix: up to 8 images, 4 videos, 4 audio files. Video maximum 20 MB; image/audio maximum 10 MB. Audio/video each <=15 seconds, separately <=20 seconds combined. Keyframes cannot be mixed with ordinary references. Set image roles using Role. Keyframe charges are not specified by the supplied API documentation; displayed estimate excludes any such fee. Promotional rates may change.

FFmpeg helper is installed by Install.bat. Existing installations: extract over existing files and run Install.bat once to add the helper. Original videos and user settings are preserved. Existing illustrated v0.5.1 guide remains included; new controls are described here. MartLLM compatibility depends on model schema.


### v0.6.4 Alpha
Prompt-first layout: empty reference strip collapses, prompt minimum height increased, character count moved to header, compact spacing and technical log closed by default.

### v0.6.5 Alpha
- Select OMNI references and press Delete to detach them from the current generation. Ctrl/Shift supports multiple selections. Original files and library assets are preserved. The shortcut is scoped to the reference list.
