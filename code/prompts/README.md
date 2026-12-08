# BuildArena prompt versions

- [Version 3, current default](oneshot_v3/README.md): all engineering checks retained, concise construction output, no standalone engineering report.
- [Version 2, historical](oneshot_v2/README.md): first structured role adaptation, including the extra report-output directive.

Every future Plan saves its exact combined prompt, adaptation audit and version. Completed run prompts are preserved separately in their run directories. Render/check the active version with code/scripts/render_one_shot_prompts.py; this does not call an API or control Besiege.
