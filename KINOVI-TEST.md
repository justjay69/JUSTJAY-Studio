# JUSTJAY Studio v0.7.0 Alpha — Kinovi test update

## Install (existing v0.6.9)
1. Close Studio. Back up studio.py in your existing installation (e.g. studio-v069.bak).
2. Extract this ZIP directly into C:\JUSTJAY-Studio, replacing studio.py. Leave .venv, settings.json, Docs, Library, Projects and Output untouched.
3. Run your existing Start.bat. No new dependencies are required.
4. Choose Kinovi AI in the provider selector, click API key and enter your Kinovi API key locally. Refresh models. The app requests the complete paginated live API catalog. It does not hardcode MAGI2, MiniMax or other models.
5. Open Filters to search for MAGI2 or MiniMax and choose a model. Model info shows the returned schema and price variants. Compare prices currently shows raw catalog JSON, not a normalized comparison table.
6. First try a small text-to-image request. Validate live credits first (no generation fee), then review the displayed estimated credits and whole-credit submission ceiling. Click Generate and confirm the paid request only if you accept it. For usage-priced tasks, final reconciliation may exceed the submission amount.
7. Add local references when supported by a model's published URL fields. Quote validation asks before transferring files to Kinovi temporary storage. Model-specific fields are editable; arrays/objects/numbers use JSON syntax. Unmapped reference roles, invalid schemas or inputs prevent submission. Some models may require explicit manual URL fields or model-specific modes. Uploaded links expire after seven days; revalidate a restored project.
8. Outputs and task IDs are stored in the existing Output folder and Library. Resume job opens an interrupted manifest; never submit again blindly if no task ID was recorded after a network failure. Stop waiting does not cancel the provider task.

## Test scope
- Existing MartLLM and Vivix routes are retained; new Kinovi routes use a separate credential and MCP endpoint. Full live model discovery, schema-driven settings, credit estimate, submit cap, polling, download, history, project restoration, recovery are implemented for testing.
- Existing illustrated documentation remains v0.6.9. This file documents the new Alpha.
- Announced/non-routable models are not included by Kinovi's live list_models endpoint. Unconvertible model schemas remain visible but cannot be submitted. Advanced model-specific media roles are not exhaustively mapped.
- Five offline mocked adapter tests passed; all Python modules compiled. No authenticated requests, paid jobs, Windows/PySide6 GUI test or GitHub commit were performed. Actual catalog fields, optional schema variants, media compatibility and end-to-end job recovery still require live testing. The test uses the documented MCP beta API and may need adjustments if provider response shapes differ.
- To roll back, close Studio, restore your backed-up studio.py, remove kinovi.py and kinovi_ui.py if desired. If the saved provider was Kinovi, select MartLLM or Vivix after restarting; existing keys and files are retained.

Official documentation: https://kinovi.ai/docs/mcp and https://kinovi.ai/docs/api
