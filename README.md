# JUSTJAY Studio

**v0.7.3 Alpha · AI Creative Workspace for Windows**

JUSTJAY Studio is a standalone Python desktop application for creating AI-generated media with your own provider accounts. One workspace for model selection, prompts, references, generation, playback and asset management. No local GPU, database or ComfyUI required.

## Supported providers

| Provider | Models | Pricing and generation |
| --- | --- | --- |
| MartLLM | Dynamic image and video catalog | Live price validation and spending protection |
| Vivix AI | W1.2, Auto, Fast and Ultra Fast | Local credit and USD estimates; direct generation |
| Kinovi AI (new in v0.7.0) | Live, paginated model catalog, including MAGI2 and MiniMax when available | Live credit estimates, submission credit ceiling, task polling and downloads |

Model availability, supported media, settings and pricing depend on the selected provider and model. Each provider uses its own API key and account.

## What's new in v0.7.3 Alpha

- Simplified Kinovi model settings with automatic reference URLs and optional seed controls.
- Model-specific duration dropdowns; a Studio-wide duration preference starts at 10 seconds and persists across providers and restarts. Unsupported values fall back without changing the preference.
- Prefer 9:16, lowest advertised resolution and enabled audio where supported.
- Video and audio reference thumbnails show source duration without changing output duration.
- Automatically select HappyWan combined-route mode from reference roles.
- Save Project and Load Project labels and shared Projects folder.
- MartLLM supports reference_video_urls and related field aliases; refresh live model schema before video-reference quotes and invalidate older schema caches.
- Preserve the Windows media backend and existing spending protections; no new dependencies.
- 60 offline tests passed on the cumulative test package. Maintainer confirmed the final MartLLM fix worked locally; comprehensive live model coverage is not certified.

## Previous release: v0.7.2 Alpha

- Windows Media Foundation is the default playback backend on Windows, addressing audio startup delays and freezes observed with FFmpeg on the maintainer's PC.
- Loading, buffering and playback error indicators.
- Optional FFmpeg fallback: close Studio and run `Start-FFmpeg.bat`; `Start-Software.bat` disables FFmpeg hardware decoding.
- Fixed unwanted I-beam cursors outside text fields.
- Clear Prompt button with undo support and timestamped, deduplicated generation status logs.
- No new dependencies or changes to the three provider integrations.

See [v0.7.2 update notes](UPDATE-0.7.2.txt) for more details.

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
3. Run `Install.bat` to set up the Python 3.11/3.12 environment and dependencies.
4. Run `Start.bat`, select a provider and enter your own API key locally.

### Existing installation

Close Studio and back up your installation. Extract the updated application files over the existing Studio folder and run `Start.bat`. Preserve `.venv`, `settings.json`, `Library`, `Projects` and `Output`. The v0.7.3 update requires no new dependencies.

## Getting started

1. Select MartLLM, Vivix AI or Kinovi AI from the provider selector.
2. Click **API key** to configure that provider. Refresh models and balance where supported.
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

- [Kinovi AI — v0.7.0 Alpha setup and test guide](KINOVI-TEST.md)
- [Illustrated documentation index](DOCS/README.md)
- [Interactive user guide](DOCS/User-Guide.html)
- [Visual manual (PDF)](DOCS/User-Manual.pdf)
- [Quick start (PDF)](DOCS/Quick-Start.pdf)
- [Version history](CHANGELOG.md)

Open **User guide** in Studio or run `Open-User-Guide.bat` for the offline illustrated HTML guide. The existing illustrated guides cover v0.6.9; use the Kinovi guide for the new v0.7.0 workflow.

## Development and Alpha status

Public Alpha; direct commits to `main`. The v0.7.3 cumulative update was accepted after local Windows user testing. The v0.7.2 media backend is retained. Compatibility with all codecs and Windows systems is not guaranteed. Five offline mocked Kinovi adapter tests passed and Python modules compiled during the build. This is not a comprehensive live-provider or Windows compatibility certification. Kinovi uses a beta API, and advanced reference roles and schema variants may require further testing.

Keep credentials, local settings, generated media and caches out of version control. Store API keys locally using Studio's provider-specific credential storage.
