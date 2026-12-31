# JUSTJAY Studio

**v0.10.28 Alpha · AI Creative Workspace for Windows**

JUSTJAY Studio is a standalone Python desktop application for creating AI-generated media with your own provider accounts. One workspace for model selection, prompts, references, generation, playback and asset management. No local GPU, database or ComfyUI required.

## Automatic color matching in v0.10.27

When two detailed frames match closely after a small brightness or color adjustment, Studio checks for a Seamless join using the corrected frames. Look for “Color matched” under Suggested in Take Manager. The correction affects the entire incoming scene in preview and export. Original files stay unchanged. To recheck a saved join, select the incoming scene, open Review join and click Seamless. Clear Match color to keep an intentional lighting change. Preview the transition before choosing Accept join.

## Visual matching in v0.10.26

Seamless chooses the visual match even when sound is present. Nearby trims up to eight still frames total. Matching repeated motion can remove longer sections. If Studio flags audio, preview the join and listen for missing words. Choose Picture Fade to keep the full audio. The warning checks sound levels and can include background noise.

## Continuation joins in v0.10.25

Use the Join menu in Take Manager to preview a different transition without generating again. Picture Fade blends four video frames while keeping both clips and their audio at full length. Auto can suggest it when the picture does not match and audio overlap could cut dialogue. Soft Fade overlaps picture and audio. Hard Cut switches instantly. To change an existing join, double-click the incoming scene and select Picture Fade.

## Smart Continuation in v0.10.24

In Story Studio, choose Review join → Seamless. Auto checks overlapping motion, nearby still frames and shared endpoints. Select Motion, Nearby or Shared frame and click Find match to try one method. Nearby checks up to 12 frames on each side. Nearby removes at most eight still frames total. Preview quiet speech and important gestures before accepting. Hard Cut keeps both clips in full.

## Media Library in v0.10.21

Start searching as soon as the library opens. Thumbnails load as you scroll, and storage totals appear when the background scan finishes.

## Preview sizing in v0.10.18

Portrait and landscape videos fit inside Output preview and Downloader. The player keeps the full frame visible as you switch clips or resize the workspace. Use Full screen for a larger view.

## Downloader

Open **Downloader** next to Media library. Paste one public post you have permission to download. Choose a video or audio format and press **Download**. The result saves under Downloads in your output folder. Press Play to preview it, add a copy to Media Library or open it in Studio.

- **Auto** tries local processing first. If that fails, **Try API** opens paid settings. Review the format and confirm before Studio sends the link to the service.
- **Local** only uses [yt-dlp](https://github.com/yt-dlp/yt-dlp) and FFmpeg. No download API key is needed. Studio asks before installing yt-dlp and its dependencies from PyPI in its private `.download-tools` folder. Choose **Update yt-dlp** if a website changes.
- **API** uses your [Video Download API key](https://video-download-api.com/get-api-key). Choose Connect API key to save it in Windows Credential Manager. Choose Key saved to replace or remove it. The service can charge when the file is ready. Studio leaves extended-duration billing off.

### Local formats

**Check formats** contacts the source and lists video heights when provided. Best selects the best available video. A resolution cap can return a smaller file. Choose Audio to convert a track to MP3, M4A, WAV or FLAC. Source compatibility varies. Studio doesn't import browser cookies. Some YouTube formats need a [supported JavaScript runtime](https://github.com/yt-dlp/yt-dlp/wiki/EJS). Install Deno or a current supported Node.js on PATH and restart Studio.

### API formats and retries

YouTube Shorts work like individual videos. For TikTok choose 720p MP4 or MP3. For a public Instagram Reel, MP3 uses one 720p video request and local audio extraction. Facebook API support is experimental. Other public links are passed to the provider without a guarantee of support. See the [API documentation](https://video-download-api.com/api/docs).

Closing Downloader keeps work running while Studio is open. **Stop waiting** stops local work only. **Resume job** checks the same API request and restarts any partial transfer during this session while the provider link is valid. **New link** discards the job handle. If a request times out before you receive a job ID, check your provider dashboard before starting another billable request.

## Check model inputs in v0.10.14

Open Choose a model and click Image refs to sort. For a draft with three images, choose Filters → 3+ image refs. This shows models with a published limit of at least three. Clear the filter to see unchecked models. Choose Check model inputs for one model or Load missing details for the filtered list. Studio remembers checked MartLLM and Kinovi model inputs locally for each API key across restarts and catalog refreshes. Select Recheck model inputs to refresh one model. Prices refresh separately. These lookups send no prompts or media. Yes means the input exists but the maximum is unspecified. No means Studio found no ordinary image input. Unknown means support is unconfirmed. For video, check the side panel for video and audio references, frame slots and duration. Limits can depend on the mode. Validate your combination before generating.

MartLLM and Kinovi show image limits under the selected model and warn when your draft exceeds a known limit. Your references stay attached when you switch models.

## Trim playback in v0.10.13

The Trim slider now uses the same source duration as **Set start** and **Set end**. It follows playback even when the player reports a missing or incorrect duration.

## Connect a provider in v0.10.12

Select a provider at the top of Create. **Connect Provider** appears before you configure an account. You can still draft prompts, organize media and edit local videos without connecting.

- **MartLLM** — [Create an account](https://martllm.com/signup) or [open MartLLM](https://martllm.com/). Copy the first key from the dashboard or choose Dashboard → API keys.
- **Kinovi AI** — sign in to [Kinovi API Keys](https://kinovi.ai/api-keys) and create a key.
- **Vivix AI** — open the [developer platform](https://developers.vivix.ai/) and choose API Keys.
- **Dreamina Direct** — install the [official CLI](https://dreamina.capcut.com/tools/dreamina-cli) once. Choose Sign in, approve the browser request and return to Studio. No API key is needed. Use Studio → Dreamina setup to reopen setup.

For the three key-based providers, return to the setup window, paste the key and click **Save and connect**. To reopen it, select the provider and choose **Studio → API key**. Studio stores the key in Windows Credential Manager. **Key set** indicates that a key is configured. Check the balance or model catalog to verify access. Connecting does not generate media.

## Offline guide updates in v0.10.11

Studio → User guide opens the local copy in Docs. With startup checks enabled, Studio checks the guide, both PDFs and screenshots after an app upgrade restarts and on later launches. Documentation revisions can ship independently. Only missing or changed files download. The last installed guide stays usable offline. Reopen or refresh the browser tab after an update.

If startup checks are off, choose Studio → Check for updates once after restarting to refresh the guide. Close open PDFs if Windows blocks replacement, then check again. The app and guide versions can differ. The first sync from an older guide downloads about 10 MB.

While a job runs, an empty preview now reads “Generation in progress”. An existing preview keeps its filename.

## Studio Comet in v0.10.10

During generation or upscaling, the preview shows a comet over the mountains. The banner shows the job, elapsed time and latest status. The moving light indicates activity, not a completion percentage. Click the banner to switch between the previous preview and the animation. Opening another file keeps the banner visible. **Stop waiting** ends local monitoring and leaves the remote job running.

For release checks, run `python tools/test_mart_size.py` with the app dependencies installed. It uses simulated requests for four MartLLM upscalers and tests animation, preview switching, completion, failure and stopping. See **Publishing updates** below for the manifest procedure.

## MartLLM upscalers

When an upscaler offers both sizing methods, choose **Multiplier** or **Resolution** under **Output size**. Pick a factor such as 2× or a target such as 1080p. Studio sends only the active value. Changing the method clears the previous quote. Older projects containing both values open with Multiplier selected. Check the size before validating.

## Model pages

In **Choose a model**, right-click a row and choose **Open model page** or **Open model docs** to learn about that variant in your browser. Some entries offer a shared guide or provider catalog instead. Use **Copy page link** to share the address or **Copy model ID** to look up the exact variant. These actions leave your Create draft and active model unchanged.

## Model duration

In **Choose a model**, click **Max duration** to sort video models by seconds. Click again for longest first. Kinovi and MartLLM check missing limits in the background when you connect or reload the catalog. An ellipsis means pending and a dash means unavailable or inapplicable. Limits reflect the longest advertised option. Individual reference modes and settings can be more restrictive.

## Supported providers

| Provider | Models | Pricing and generation |
| --- | --- | --- |
| MartLLM | Dynamic image and video catalog | Live price validation and spending protection |
| Vivix AI | W1.2, Auto, Fast and Ultra Fast | Live W-series video credit balance and estimated generation costs |
| Kinovi AI | Live, paginated model catalog, including MAGI2 and MiniMax when available | Live credit estimates, submission credit ceiling, task polling and downloads |
| Dreamina Direct | Image and video models from the official Dreamina Canvas CLI | Live credit quotes and a per-generation spending limit |

Model availability, supported media, settings and pricing depend on the selected provider and model. MartLLM, Vivix and Kinovi use separate API keys.

## Dreamina Direct in v0.10.2 Alpha

Select **Dreamina Direct** in the provider list. The button beside it shows your connection status. Studio reuses the Dreamina Canvas CLI session for your Windows user.

- **Setup** opens installation help. Choose **Copy command**, review the official installer command and run it in PowerShell. Then choose **Sign in** in the setup dialog.
- **Sign in** starts browser authorization. Approve access there and return to Studio.
- **Connected** means Dreamina confirmed your sign-in. Click it to open setup or refresh models.

You can also open **Studio → Dreamina setup** at any time. Repeat sign-in if access expires or is revoked.

Choose a model, add your prompt and references, and select **Get credit quote**. Approving this step sends the draft and files to Dreamina. Review the quote, then click **Generate** to approve the maximum credits for this job. Studio checks the price again before submitting. If the quote changes, request a new one. If you lose the connection after submission, use **Resume job** to check the existing request before generating again.

## Video covers in v0.9.20 Alpha

In **Trim**, click or drag the timeline to seek. Playback continues if playing and stays paused if paused. Find a frame and click **Set Cover**. The thumbnail stays selected as you scrub or change the range, even when you trim that frame out. **Save trimmed copy** embeds the cover in the new MP4. Leave the range unchanged to save the full video with cover art without re-encoding. **Export frame PNG** works independently and exports the selected cover if set. Replace or clear the cover to pick another frame. Some players and platforms choose their own thumbnail. Use the PNG for manual cover uploads.

## Trim video in v0.9.15 Alpha

Open a video in Output preview and click Trim. Pause at the first moment to keep and click Set start. Set end marks where to stop. Fine-tune the times in seconds and use Preview selection before saving. **Save trimmed copy** opens a file picker in your usual output folder, respecting date folders. Choose the name and location for the new MP4. Leave **Add copy to Media Library** checked to add it to Generated Media, or clear it for a file-only export. The original stays intact.

## Expanded references in v0.9.14 Alpha

Click Expand beside References to browse a resizable grid. Choose a thumbnail size, add files or library items, and select a tile for actions. Double-click inserts its tag. Ctrl or Shift selects multiple items for removal. Changes apply immediately. Each model still has its own submission limits.

## Story Studio playback in v0.9.13 Alpha

Check elapsed and total time, adjust volume, mute, loop or change playback speed for a scene or the assembled preview. Use Full screen or double-click the video. Esc returns to Story Studio. Playback settings leave the exported MP4 unchanged.

## Playback in v0.9.12 Alpha

Click the playback bar to jump and play from that point in Output preview, fullscreen or Story Studio. Dragging the playhead keeps the current play or pause state.

## Continue Video in v0.9.10 Alpha

Continue Video and Story Studio now open in Economy mode using the final frame. Choose Premium to use the final second of video and adjust the reference length.

## Continue Video in v0.9.9 Alpha

Premium starts with the final second. Choose Preview / set range to select up to 15 seconds. Preview selection loops the reference with sound. Use range returns to Continue Video. Reset restores the final second. Ending early changes the reference only. Check Trim end in Review join before exporting. Economy still uses the final frame.

## Video continuity and Story exports in v0.9.8 Alpha

Story Studio MP4 exports now follow the Date folders setting. When enabled, exports go to the local YYYY-MM-DD folder under your selected output directory. Previews and saved story projects keep their existing locations.

Continue Video and Story Studio read the source display ratio, including rotation, and select the closest supported aspect ratio within 1.5%. If Studio cannot match the ratio, it leaves the setting unchanged and asks you to check framing.

## Continue Video in v0.9.7 Alpha

Economy uses the final frame and hides video duration, cast and reference retention controls. Switch back to Premium to restore your choices while the dialog is open.

## Dropdowns in v0.9.6 Alpha

Dropdown arrows now sit inside the rounded field border across Studio.

## Open Creation in v0.9.5 Alpha

Choose Project → Open creation to browse video, image and audio files. Studio automatically looks for the matching generation JSON so you can restore the original settings. To open a JSON file directly, choose Project → Load Project.

## Reference controls in v0.9.4 Alpha

Select a thumbnail to see actions beside References. Use Preview, Insert tag, Relink or Remove directly. Role lets you assign an image as the first or last frame. Use Cameos to manage automatically attached resources. Remove detaches a reference from the generation and keeps the library file.

## Popup contrast in v0.9.3 Alpha

Studio dialogs and menus use a blue-gray background and a lavender outline to separate them from the main workspace. Windows controls the appearance of native file pickers.

## Cameos in v0.9.2 Alpha

Use your normal shortcut or Start.bat. Profiles saved in the Cameos preview carry over automatically when you use the same installation.

1. Select media in **Media Library** and click **New Cameo from selection**. Assign a unique handle, up to two images, a voice recording, a video and optional description.
2. Type **@** in Create or Story Studio. Narrow the list as you type and choose a profile with Tab, Enter or a click. Repeated mentions reuse the same attachments.
3. Open **Cameos** beside Prompt to change a profile or adjust an active Cameo for this prompt. Basic uses the primary image. Enhanced adds the voice. Full consistency includes all assigned files. Clear the prompt to reset temporary choices.
4. Choose **Review provider prompt and files** to check the numbered tags and references. Use a compatible reference model. Review costs and use media and voices you have permission to share with your provider.

Profiles are stored locally in `Library/cameos.json` and link to your library files. Keep both when moving your installation. Voice and appearance matching depend on the model.

## Take Manager in v0.9.1 Alpha

Use **Prepare in Create** from Story Studio with at least one scene. Standalone Continue Video and regular generations skip this check. After generation, Studio checks the new video against the original ending locally. Open **Takes** beside the output preview to compare results again. The list is local to the active continuation. Changing the timeline, removing the continuation reference or closing Studio ends the session. Your videos stay in the Media Library.

The percentages estimate visual similarity, motion and brightness from nearby frames. They do not check dialogue, identity or story accuracy. A sustained match takes priority over a fade, with shorter trims favored at similar quality. **Preview join** loops the proposed edit with audio. **Add to Story** appends the selected take after its source. You can still adjust the join in Story Studio.

**Prepare another take** keeps the current prompt and references. In Vivix, it keeps your seed too. Clear Seed to return to Random. Review the settings and confirm generation normally. Local comparison costs no credits.

## Story Studio in v0.9.0 Alpha

Launch normally with Start.bat or your Studio shortcut. You can retire the separate Start-Story.bat preview launcher.

1. Choose **Send to Story** on a video, or open **Story Studio** and add clips with matching aspect ratios from Files or Library.
2. Select a later scene and **Review join**. Seamless looks for matching motion first. If only the opening frame closely matches the previous ending, Studio skips that one frame. Preview the join to check movement and dialogue. For a saved fade, select Seamless again to recheck the join. Double-click a later scene to review its join. Compare original frames shows the untrimmed source images. Turn it off to see your edits. Match color estimates a color correction for the whole incoming scene. Check the result in Preview transition, then choose Accept join and save the story. Story previews and MP4 exports include the correction. Source files stay unchanged. Check motion flags a possible change in movement. Seamless can detect up to 15 seconds of repeated footage. Always check dialogue before accepting trims. Soft Fade overlaps picture and sound. Cinematic Cut opens with an adjustable crop. Hard Cut keeps both clips in full. Preview the transition before accepting.
3. Use **Master Prompt** for shared details and update **Scene Prompt** for each scene. Choose **Prepare in Create** to combine both fields. For continuations, leave **Replace prompt with editable continuity instructions** checked to include them. Add images, videos and audio under **Story References** or pick them from the Library. Type @ in either prompt to insert a numbered tag or saved Cameo. Expand to review larger thumbnails. Save the story to retain links to your local library. Prepare in Create transfers attachments and adjusts tags for continuation media. Vivix requires Premium for these references. Check model limits and cost before generating. Send the result back to the timeline.
4. Save a **.jjstory** project to keep your edits. Keep source clips in place. **Preview story** creates a smaller local render. **Export MP4** renders from the originals at 24 fps and adds the result to Generated Media.

Local editing and export use no provider credits. Generating new scenes incurs normal provider charges.

## Media Library imports in v0.8.15 Alpha

Choose Import in Media Library to see the current filename, file count and progress. Cancel stops the remaining imports and keeps completed files.

## Model visibility in v0.8.14 Alpha

Select a model and click Hide model above the favorite button. To restore it, enable Show hidden at the bottom of the picker, select the row marked [Hidden] and click Unhide model. Visibility is saved per provider. Favorites and the active workspace selection stay intact.

## Audio thumbnails in v0.8.13 Alpha

Audio clips display a waveform and duration in the Media Library. Studio analyzes clips locally in the background and caches the results. A speaker appears while loading or if the clip is unavailable, too long or unreadable. Right-click a clip and choose Regenerate thumbnail to retry.

## Two-way catalog loading in v0.8.12 Alpha

Choose MartLLM or Kinovi AI in the picker to load its models with your saved key. All loaded providers checks both catalogs. Browsing leaves the workspace unchanged until you click Select model.

## Kinovi catalog loading in v0.8.11 Alpha

With a saved Kinovi key, choosing Kinovi AI or All loaded providers in the picker loads a missing Kinovi catalog in the background. Retry Kinovi is available if the list fails to load. Your workspace provider stays selected until you choose a model.

## Model picker preferences in v0.8.10 Alpha

Studio starts on All types and remembers the last type you choose across all providers and restarts. Each provider and the All loaded providers view remember their own Favorites toggle and sort order. Closing the picker saves your changes, even without selecting a model. The picker opens on your workspace provider with a fresh search.

## Kinovi starting rates in v0.8.9 Alpha

Refreshing Kinovi models also checks [public pricing](https://kinovi.ai/pricing) without sending your API key. Click Rate to compare starting prices within each unit. Combined models may show the lowest listed mode, identified in the details. Unpriced entries fall back to catalog credits or Live quote. Validate live credits for your actual settings and references before generating.

## Model sorting in v0.8.8 Alpha

Click Rate for the lowest listed rates first within each currency and billing unit. Click again for highest first. Models without a listed rate stay last. Click Model, Provider, Type or the star header to sort those columns. Row stars still toggle favorites. Validate the price for your specific settings before generating.

## Windows taskbar in v0.8.7 Alpha

Studio sets the same Windows app identity as the JUSTJAY Studio shortcut before opening its first window, including after an automatic update. Keep the existing purple shortcut pinned.

## Media Library filenames in v0.8.6 Alpha

Preview, Previous, Next, deletion prompts and Save As now use the Media Library name with the file extension. Hover over the preview filename for the actual storage path. Existing files and project links stay in place.

## Output filenames in v0.8.5 Alpha

New outputs use local time at filename reservation. For example, `W1.2_26354_010725.mp4` and `W1.2_26354_010725.json` share a name for day 354 of 2026 at 01:07:25. Story exports use the same pattern with a Story prefix. Custom names still precede the model. Same-second collisions add `_02`, `_03` and so on. Batch media add `_item01`, `_item02` and share a JSON manifest. History Rename and Save As reserve a fresh name and preserve the creation ID. Existing files keep their names.

Keep `creation_numbers.sqlite3` in your Studio folder. It remembers issued numbers across date folders and restarts on this installation. Independent installations may issue the same number.

## Audio references in v0.8.4 Alpha

Studio now sends a single audio reference as a list when the MartLLM model requires one. Multiple recordings keep their reference order. Models that expect one file ID still receive a single value.

## Preview navigation in v0.8.3 Alpha

Use **Previous** and **Next** above the preview to review the current Media Library or History results in order. The counter shows your position. Direct output previews use the same output folder, newest first. Confirming a deletion advances to the next item, or the previous one at the end. Cancel keeps your place. **Clear preview** ends the review.

## Preview controls in v0.8.2 Alpha

**Clear preview** unloads the current media and keeps the file. **Delete…** asks for confirmation before moving a library item to Library Trash or a generated output to the Windows Recycle Bin. Project files and generation history stay in place. Remove active references and wait for jobs to finish before deleting. External files can be unloaded.

If a library file is missing, **Remove entry…** moves the entry to Library Trash. You can restore it from the Media Library. Restoring the entry does not recover a missing file.

## Automatic updates since v0.8.1 Alpha

Studio checks this public GitHub repository once shortly after launch. Use **Studio → Check for updates…** to check manually, or turn off **Check for updates on startup**. Checks require no provider key and send no project data. Background check failures are silent. A manual check reports connection problems.

Save your project and close other Studio instances before choosing **Update and restart**. Choose **Later** to keep working. App updates replace the listed modules and release manifest. Studio verifies and installs documentation separately, without a second restart. Previous copies go in dated folders under `UpdateBackups`. To restore a backup, close Studio and copy its contents back into the application directory. Existing settings, media, projects and virtual environment stay in place. Earlier versions need a one-time manual upgrade.

### Publishing updates

For compatible releases, bump VERSION in studio_updates.py and the window titles, then run `python tools/build_update.py "Release notes"` from a clean checkout. Commit studio-update.json alongside the exact module files on main. The client fetches files from one pinned commit and checks their SHA-256 hashes after normalizing CRLF. This trusts the GitHub repository and HTTPS. New dependencies or changes to the module list require a full installer and a new manifest format. Routine commits without an app version bump do not trigger an app restart.

For a guide-only release, update DOCS, then run `python tools/build_update.py --docs-only X.Y.Z` with a higher numeric guide revision. Commit the changed files and studio-update.json together. Run `python tools/test_docs_update.py` to check downloads, offline behavior, rollback and repair. Keep the app module list unchanged. Guide updates do not delete other files in Docs.

## What's new in v0.8.0 Alpha

- The workspace puts the prompt above references and groups pricing and generation controls together. Use **Project** for saved work and **Studio** for provider settings, pricing tools and help.
- Click the model name to search the active provider. Select **All loaded providers** to compare catalogs loaded in this session. Rates are displayed when available. Validate live pricing where required.
- Click a star in the picker to add or remove a favorite. Opening the picker on a starred model preselects Favorites.
- The media library has a selection preview and improved thumbnail sizing. Supported Windows versions use dark native title bars.

## Previous changes in v0.7.3 Alpha

- Simplified Kinovi creative controls and automatic reference URL handling.
- Model-specific duration dropdowns; the shared duration preference starts at 10 seconds and persists across providers and restarts. Unsupported values fall back without overwriting that preference.
- Prefer 9:16, lowest supported resolution and enabled audio where supported. Vivix audio is provider-managed.
- Video and audio reference thumbnails show source duration without changing output duration.
- Automatic HappyWan combined-route mode selection from reference roles.
- Save Project and Load Project share the Projects folder.
- MartLLM recognizes reference_video_urls and refreshes the selected model's live schema before video-reference validation.
- Windows native playback, loading/buffering indicators, manual FFmpeg fallback, cursor correction, Clear Prompt with undo and deduplicated timestamped generation logs are retained from v0.7.2.
- No new dependencies. Existing provider spending protections are retained.

## Kinovi integration (v0.7.0 Alpha)

- Added Kinovi AI as the third provider using its MCP beta API.
- Live model discovery, search and filters without a hardcoded Kinovi model list.
- Schema-driven model settings, model information and catalog pricing details.
- Live credit validation and confirmation before paid submission.
- Supported reference uploads, output downloads, history, project restoration and interrupted job recovery.
- Retains existing MartLLM and Vivix workflows and the existing Studio workspace.

See the [Kinovi setup and test guide](KINOVI-TEST.md) for detailed instructions and limitations.

## Install or update

### New installation

1. Download the [repository ZIP](https://github.com/justjay69/JUSTJAY-Studio/archive/refs/heads/main.zip).
2. Extract the files into a writable Windows folder, such as `C:\JUSTJAY-Studio`. Do not run the application inside the ZIP.
3. Run `Install.bat`. Setup detects standard 64-bit Python 3.11 through 3.14 and offers Python 3.12 if none is found. If a previous setup left a broken `.venv`, close Studio and rename that folder to an unused backup name before retrying.
4. Setup creates purple **JUSTJAY Studio** shortcuts on your Desktop and Start menu and launches Studio. Choose a provider and connect your account. Use either shortcut or `Start.bat` next time.

Keep the extracted folder in place. Running `Install.bat` again restores missing shortcuts and leaves existing shortcuts alone. If Windows blocks shortcut creation, launch with `Start.bat`.

### Existing installation

Close Studio and back up your installation. Extract the updated application files over the existing Studio folder and run `Start.bat`. Preserve `.venv`, `settings.json`, `Library`, `Projects` and `Output`. The v0.8.0 update requires no new dependencies. Your separate Alpha 3 test folder stays independent. Settings and media from that folder are not migrated automatically.

## Getting started

1. Choose MartLLM, Vivix AI, Kinovi AI or Dreamina Direct. For Dreamina, follow the Dreamina Direct setup above and skip the API key step.
2. For MartLLM, Vivix AI and Kinovi AI, choose **Studio → API key** to connect the selected provider. Open **Choose a model** to check rates. Use **Refresh models** at the bottom of that window to reload the selected catalog early.

   Studio caches catalogs locally for seven days. The next use after expiry triggers a background refresh. Opening and sorting the list use saved durations. Kinovi and MartLLM keep known maximum durations across catalog refreshes and updates. Connecting a provider or loading a full catalog checks missing durations in the background. You can close the picker and keep using Studio. A dash means no limit is known. Use **Load missing details** for the filtered list. Kinovi public rates and MartLLM list prices update in the background when you open the picker. MartLLM supplies prices with the catalog, so only pricing changes are applied between full refreshes. Dreamina uses live quotes and Vivix uses configured rates. Always validate the price before generating.
3. Choose a model, enter a prompt and attach any supported references.
4. Configure the available model settings, such as duration, resolution, aspect ratio or audio.
5. Review pricing and validate live costs where supported. Confirm the paid generation.
6. Preview, save and organize your results using the existing output and media library tools.

For Kinovi, refresh the live catalog and use **Filters** to search for MAGI2, MiniMax or other available models. Start with a small text-to-image request and validate live credits before generating. Usage-priced jobs may have final charges that differ from the submission ceiling. Reference uploads require consent during validation; temporary links expire after seven days. Kinovi's price comparison currently displays raw catalog JSON.

## Workspace features

- Model browsing, filtering, pricing and model-specific controls.
- Image, video and audio reference management where supported by the model.
- Prompt editing, generation settings and provider-specific cost controls.
- Media preview, playback, downloads, asset library and organization.
- Saved projects, generation history, continuation and supported job recovery.

Stopping local polling does not cancel a remote task. If a submission fails without a recorded task ID, check the provider before resubmitting to avoid duplicate charges.

## Documentation

- [Kinovi AI — setup and limitations](KINOVI-TEST.md)
- [Illustrated documentation index](DOCS/README.md)
- [Interactive user guide](DOCS/User-Guide.html)
- [Visual manual (PDF)](DOCS/User-Manual.pdf)
- [Quick start (PDF)](DOCS/Quick-Start.pdf)
- [Version history](CHANGELOG.md)

Open **Studio → User guide** in Studio or run `Open-User-Guide.bat` for the offline illustrated HTML guide. The v0.10.28 guide includes 43 screenshots covering all four providers, Cameos, Story Studio, Take Manager, trimming, upscaling, Studio Comet and job recovery. Screenshots show offline examples. Confirm live settings and charges in your account.

## Development and Alpha status

Public Alpha. The desktop UI was tested offline with simulated catalogs. Windows playback and paid generation have not been reverified for this release. Kinovi uses a beta API, and advanced reference roles and schema variants may require further testing.

Keep credentials, local settings, generated media and caches out of version control. Store API keys locally using Studio's provider-specific credential storage.
