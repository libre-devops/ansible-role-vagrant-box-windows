# Libre DevOps Ansible role libre_devops.vagrant_box_windows. Run `just` to list the recipes.
#
# CI runs these same recipes, so a local run shows what CI will do. You need uv
# (https://docs.astral.sh/uv/), and podman or docker for lint-powershell. Install just with `uv tool install rust-just`
# or `brew install just`.

set shell := ["bash", "-euo", "pipefail", "-c"]

role := "libre_devops.vagrant_box_windows"
github_owner := "libre-devops"
github_repo := "ansible-role-vagrant-box-windows"

# List the recipes.
default:
    @just --list

# Install the pinned Python tools and the collections, and make this checkout findable by its role name.
deps:
    uv sync --locked
    uv run ansible-galaxy collection install -r requirements.yml -p .ansible/collections
    mkdir -p .ansible/roles && ln -sfn "$PWD" '.ansible/roles/{{ role }}'

# Lint the YAML, the role (ansible-lint, production profile), the Python tests and the workflows (zizmor).
lint: deps
    uv run yamllint .
    uv run ansible-lint
    uv run ruff check tests
    uv run ruff format --check tests
    uv run zizmor --offline .github/workflows

# Render the role's templates and check them: well-formed XML, PowerShell that parses, values escaped.
unit: deps
    uv run pytest -q

# Lint the PowerShell in the tasks and templates with PSScriptAnalyzer, in the Libre DevOps powershell image (needs podman or docker).
lint-powershell: deps
    scripts/lint-powershell.sh

# Run the role on a real Windows VM: just live inventory.ini -e vagrant_box_windows_generalise=false
live inventory *args: deps
    uv run ansible-playbook -i '{{ inventory }}' examples/playbook.yml {{ args }}

# Scan the full git history for secrets (needs gitleaks on PATH).
secrets:
    gitleaks git --redact --verbose .

# Tag a release and push the tag. CI then imports it into Galaxy: just release 1.0.0
release version:
    [[ '{{ version }}' =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "version must be semver, for example 1.0.0" >&2; exit 1; }
    git tag -a '{{ version }}' -m 'Release {{ version }}'
    git push origin '{{ version }}'

# scripts/galaxy-import.py says why this does not use `ansible-galaxy role import`.
# Import a release tag into Galaxy, then install it from Galaxy to check (needs GALAXY_API_KEY): just galaxy-import 1.0.0
galaxy-import tag:
    [[ '{{ tag }}' =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "tag must be semver, for example 1.0.0" >&2; exit 1; }
    uv run --no-project python scripts/galaxy-import.py '{{ role }}' '{{ github_owner }}' '{{ github_repo }}' '{{ tag }}'
    dir="$(mktemp -d)" && trap 'rm -rf "$dir"' EXIT && uv run ansible-galaxy role install --roles-path "$dir" '{{ role }},{{ tag }}'
