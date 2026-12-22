# Contributing

Issues and pull requests are welcome. Open an issue first for anything large, so we can agree the approach before you write it.

## Set up

You need [uv](https://docs.astral.sh/uv/) and [just](https://github.com/casey/just), and [podman](https://podman.io/) or Docker for the PowerShell lint. Then:

```bash
just deps      # pinned Python tools and the collections
just lint             # yamllint, ansible-lint (production profile), ruff, zizmor
just unit             # render and check the templates
just lint-powershell  # PSScriptAnalyzer
```

`just` on its own lists every recipe.

## Rules

- Every variable is in `defaults/main.yml`, `meta/argument_specs.yml` and the README variables table, with the same default and description in all three.
- Internal variables start with `__vagrant_box_windows_` and are set or registered in tasks.
- **Sysprep comes last.** Anything that can change Windows runs before `generalise.yml`, which must stay the last step.
- **Nothing signs in early.** WinRM and OpenSSH stay off in the box until a new VM's own setup has finished.
- Say in the pull request which Windows release and build you ran a change to the tasks against.
- Docs and comments are in British English.

## Commits and releases

Write commit subjects in the imperative, wrapped at 72 characters. Add an entry under Unreleased in `CHANGELOG.md`.

Maintainers release with `just release 1.2.3`, which tags and pushes. The Release workflow then creates the GitHub release and imports the tag into Galaxy.
