# Kinovi AI — v0.7.3 Alpha setup and limitations

## Connect and choose a model

1. Install or update Studio, then launch Start.bat. Select Kinovi AI and enter your own API key via API key. Credentials stay in local credential storage.
2. Refresh models and balance. The catalog is paginated and loaded live, not hardcoded. Search using Filters. Model info shows the returned contract; Compare prices currently displays raw catalog JSON.
3. Select a model. Studio shows supported creative settings, optional seed under Settings, and required unresolved parameters. Optional internal fields are left to provider defaults. Reference URL fields are not exposed.
4. The shared duration preference begins at 10s and persists when manually changed. Preferred aspect ratio is 9:16; resolution defaults to the lowest advertised option; selectable audio defaults to on. Model compatibility and restored settings take precedence.

## Reference generation

Add local files through the Omni References pane and insert tags into your prompt. Set First frame or Last frame roles only for models that support them. Studio maps advertised fields automatically and checks the full schema. For happywan-video-generation, ordinary references select reference mode and explicit first/last-frame roles select keyframe mode. Ambiguous mappings and conflicting roles are rejected. Choose a dedicated keyframe route if needed. No manual URL field is available in the simplified interface.

## Validate and submit

Click Validate live credits before Generate. If references are loaded, approve the upload to temporary storage; validation is not a paid generation. Temporary links expire after seven days. Review the estimated credits and whole-credit submission ceiling. Usage-based final charges may differ. Confirm the paid generation only if acceptable. Quotes expire after five minutes; revalidate after changes or restoring a project.

Studio records task IDs and downloads results to the configured Output folder. Stop waiting does not cancel a remote task. Resume job uses a recorded interrupted task; if no task ID was recorded after a failure, check the provider dashboard before submitting again.

## Limitations and troubleshooting

Kinovi uses a beta API. Available models, schema projections, reference types and roles vary. Unsupported or ambiguous contracts may need a model-specific fix; Studio does not guess unknown URL mappings. Older saved projects may report settings that have been hidden or changed. Review the Technical log and Model info before reporting errors. Include the model ID, task ID if present, version and redacted error text; never share credentials or temporary upload URLs.

See [full user guide](DOCS/User-Guide.html) and [quick start](DOCS/Quick-Start.pdf). Official provider documentation: https://kinovi.ai/docs/mcp and https://kinovi.ai/docs/api.
