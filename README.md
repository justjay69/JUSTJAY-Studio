# JUSTJAY Studio

**v0.7.3 Alpha · AI Creative Workspace for Windows**

JUSTJAY Studio is a standalone Python desktop application for creating AI-generated media with your own provider accounts. One workspace for model selection, prompts, references, generation, playback and asset management. No local GPU, database or ComfyUI required.

## Supported providers

| Provider | Models | Pricing and generation |
| --- | --- | --- |
| MartLLM | Dynamic image and video catalog | Live price validation and spending protection |
| Vivix AI | W1.2, Auto, Fast and Ultra Fast | Local credit and USD estimates; direct generation |
| Kinovi AI | Live, paginated model catalog, including MAGI2 and MiniMax when available | Live credit estimates, submission credit ceiling, task polling and downloads |

Model availability, supported media, settings and pricing depend on the selected provider and model. Each provider uses its own API key and account.

## What's new in v0.7.3 Alpha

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

- [Kinovi AI — setup and limitations](KINOVI-TEST.md)
- [Illustrated documentation index](DOCS/README.md)
- [Interactive user guide](DOCS/User-Guide.html)
- [Visual manual (PDF)](DOCS/User-Manual.pdf)
- [Quick start (PDF)](DOCS/Quick-Start.pdf)
- [Version history](CHANGELOG.md)

Open **User guide** in Studio or run `Open-User-Guide.bat` for the offline illustrated HTML guide. The written guides now cover v0.7.3; illustrations use fresh v0.7.3 offline demonstration captures, including audio duration badges.

## Development and Alpha status

Public Alpha; direct commits to `main`. The v0.7.3 cumulative release was accepted after local user testing, including the final MartLLM reference fix. The v0.7.2 media backend is retained. 60 offline tests passed on the cumulative release test package. The audio duration update is published on GitHub and was confirmed visible in the supplied offline Windows captures. This is not a comprehensive live-provider or Windows compatibility certification. Kinovi uses a beta API, and advanced reference roles and schema variants may require further testing.

Keep credentials, local settings, generated media and caches out of version control. Store API keys locally using Studio's provider-specific credential storage.
