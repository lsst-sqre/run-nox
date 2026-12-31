# run-nox

This is a [composite GitHub Action](https://docs.github.com/en/actions/creating-actions/creating-a-composite-action) for running CI tasks through [nox](https://nox.thea.codes/en/stable/).

The action:

1. Sets up Python
2. Installs pinned versions of pip and nox
3. Caches the nox sessions
4. Runs nox with the sessions you specify

## Example usage

```yaml
name: Python CI

"on":
  push:
    tags:
      - "*"
    branches:
      - "main"
  pull_request: {}

jobs:
  tests:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python:
          - "3.13"

    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          fetch-depth: 0 # full history for setuptools_scm

      - name: Run nox
        uses: lsst-sqre/run-nox@c5e40e7972ae3d6a6b440e299676e385a2d21a3d # v1.1.4
        with:
          python-version: ${{ matrix.python }}
          nox-sessions: "typing test"
          cache-dependency: "**/requirements/*.txt"
```

## Pinning the action

Reference the action by the full commit SHA of a release, with the version in a trailing comment:

```yaml
- uses: lsst-sqre/run-nox@c5e40e7972ae3d6a6b440e299676e385a2d21a3d # v1.1.4
```

A commit SHA names one immutable commit, so the job runs exactly the code of that release, including the versions of pip and nox that the release pins. The floating major tag (`v1`) moves with every release, and `lsst-sqre/run-nox@v1` picks up each new release without a change in your repository.

The SHA of each release is the commit its `vX.Y.Z` tag points to, shown on the [releases page](https://github.com/lsst-sqre/run-nox/releases) and by:

```sh
gh api repos/lsst-sqre/run-nox/commits/v1.1.4 --jq .sha
```

Let Dependabot keep the pin current. With the version comment in place it updates the SHA and the comment together:

```yaml
# .github/dependabot.yml
version: 2
updates:
  - package-ecosystem: "github-actions"
    directory: "/"
    schedule:
      interval: "monthly"
```

## Inputs

- `cache-dependency` (string, optional) Glob pattern matching the files that contribute to which dependencies are installed in the nox sessions. This should match either the contributing frozen dependency files or the contributing `pyproject.toml` files. Unfortunately due to limitations in the GitHub Actions syntax only a single glob pattern is supported. Default is `pyproject.toml`.
- `cache-key-prefix` (string, optional) Prefix for the nox environment cache key. Set to distinguish from other caches. Default is `nox`.
- `nox-sessions` (string, required) The nox sessions to run, as a space-separated list. Example: `typing test` to run a type checking session and a Python test session.
- `nox-package` (string, optional) Pip requirement for nox itself (arguments to `pip install`). Default is `nox[uv]`, which installs the versions of nox, uv and their dependencies that this release of the action pins (see [Pinned versions of pip and nox](#pinned-versions-of-pip-and-nox)). Any other value is passed to `pip install --upgrade` with whatever version constraints it carries.
- `nox-posargs` (string, optional) Space-separated command line arguments to pass to the nox command. The positional arguments are made available as the `session.posargs` attribute to nox sessions. Default is not to pass any arguments.
- `python-version` (string, required) The Python version.
- `use-cache` (boolean, optional) Flag to enable caching of the nox environment. Default is `true`.

`nox-sessions`, `nox-posargs` and `nox-package` are split into words the way a shell splits them, so quotes group words: `nox-posargs: "-k 'first and second'"` passes two arguments. The values are not run through a shell. Variables such as `$HOME`, globs and command substitutions are passed on literally; use a workflow expression such as `${{ github.workspace }}` or `${{ env.NAME }}` to build an input from other values.

## Outputs

No outputs.

## Pinned versions of pip and nox

With the default `nox-package`, the action installs pip, nox, uv and their dependencies from the requirements files in its `requirements/` directory, which pin exact versions and file hashes. A release of the action therefore always installs the same versions, and they change only with a new release.

The pinned versions need Python 3.11 or later. With an older `python-version` the action logs a warning and installs the latest pip and nox available for that Python.

To choose the nox version yourself, set `nox-package` to a requirement such as `nox[uv]==2026.10.20`. pip is still installed from the pinned file.

## The nox environment cache

The cache key of the `.nox` directory is made of `cache-key-prefix`, the Git ref, the job ID, the location of the Python installation, and a hash of `noxfile.py` and the files matched by `cache-dependency`. Environments are therefore restored only into later runs of the same job on the same branch, tag or pull request. The first run on a new branch or pull request, and the run for a new tag, start without a cache.

## Developer guide

This repository provides a **composite** GitHub Action, a type of action that packages multiple regular actions into a single step.
We do this to make the GitHub Actions workflows of all our software projects more consistent and easier to maintain.
[You can learn more about composite actions in the GitHub documentation.](https://docs.github.com/en/actions/creating-actions/creating-a-composite-action)

The `Test` workflow runs the action from the checkout against the small nox project in `tests/`, on the oldest and newest Python the pinned requirements support, with a custom `nox-package`, and on a Python older than the pins support.

### Lint hooks

[prek](https://github.com/j178/prek) runs the hooks in `.pre-commit-config.yaml`.
The `Lint` workflow runs them on every push and pull request, with the prek release that `requirements/prek.txt` pins.
`make init` installs that prek release with pip, and the git hook that runs the hooks on each commit in your clone.
prek runs `check-yaml` and `trailing-whitespace` with its own implementation of those hooks, and the two check-jsonschema hooks from their hook repository.
To run every hook on every file, as the workflow does:

```sh
prek run --all-files
```

Each hook repository is pinned to a commit, with the tag of that commit in a comment (`rev: <commit SHA>  # frozen: <tag>`).
The pin covers the hook repository only: when prek sets up a hook, the Python packages that the hook depends on are still installed from PyPI at their newest versions.
Dependabot updates the commit and the comment together each month, once a release is seven days old.
To update the hooks by hand:

```sh
prek autoupdate --freeze --cooldown-days 7 \
  --exclude-tag '*-{alpha,beta,rc}*' \
  --exclude-tag '*[0-9]{a,b,rc}[0-9]*' \
  --exclude-tag '*.dev[0-9]*'
```

`--freeze` keeps the commits and their comments, `--cooldown-days 7` leaves out releases that are less than seven days old, and the `--exclude-tag` patterns leave out pre-release tags such as `v4.0.0-alpha.8`, `10.0.0b4`, `1.0rc1` and `1.0.dev1`.
Don't run a plain `prek autoupdate`: it replaces the commits with tags, and it takes a pre-release when that is the newest tag.

### Pinned requirements

The files in `requirements/` pin what the action installs (`pip.txt`, `nox.txt`) and what the `Lint` workflow and `make init` install (`prek.txt`).
`prek.txt` pins prek and uv: prek builds the Python environments of the hooks with uv. It uses a uv that is installed next to it or is on the `PATH`, and downloads one otherwise, so the file gives the `Lint` workflow a pinned uv.
Dependabot updates the versions and hashes monthly, alongside the actions that `action.yaml` and the workflows use.
Every Dependabot version update in this repository (the actions, these files and the lint hooks) waits until a release is seven days old. Dependabot security updates do not wait.
Dependabot does not add or remove packages, so when an update changes what a pinned package depends on (the `Test` or `Lint` workflow fails to install), regenerate the file with the `uv pip compile` command in its header.
Adding `--exclude-newer <date>` to that command leaves out releases newer than the date.

If an update needs a newer Python than the current minimum, raise `PINNED_MINIMUM_PYTHON` in `action.yaml` and the Python versions in `.github/workflows/test.yaml` in the same pull request.

### Releasing

Choose the [semantic version](https://semver.org) based on compatibility for users of this action. If backwards compatibility is broken, bump the major version.

1. Create the release in the GitHub Releases UI with a new tag of the form `vX.Y.Z`, targeting `main`. The tag must have exactly that form and point to a commit on `main`. Publishing the release creates the tag, which starts the `Update major version tag` workflow:
   - `verify` checks the form of the tag and that it is on `main`;
   - `update-majorver` waits for approval in the `release` environment, then moves the floating major tag (`v1`, `v2`) to the tagged commit.
2. Approve the `update-majorver` job from the workflow run page (**Review deployments**).
3. Update the pinned SHA in this README's examples to the new release.

Only a repository administrator can create a `vX.Y.Z` tag, so an administrator publishes the release. Release tags are permanent: a tag ruleset blocks moving or deleting `vX.Y.Z` tags, and releases are immutable. If a release is wrong, fix it in a new version.

#### Release configuration

The `update-majorver` job checks nothing out and runs no code from the repository. The only action it uses is GitHub's `actions/create-github-app-token`, pinned by commit. The pieces it depends on are repository settings:

| Setting | Purpose |
| ------- | ------- |
| `release` environment | Required reviewer, no administrator bypass, deployments limited to `v*.*.*` tags. |
| Release GitHub App (`run-nox-release`) | Owned by the organization and installed on this repository only, with the single permission "Contents: Read and write". It is used only to push the floating `vX` tag. |
| `RELEASE_APP_CLIENT_ID` variable and `RELEASE_APP_PRIVATE_KEY` secret of the `release` environment | The App's client ID and private key. The key is readable only by a job running in the environment, so only after approval. The job exchanges it for a one-hour token limited to this repository. |
| Tag ruleset for `vX.Y.Z` | Blocks updating and deleting version tags. |
| Tag ruleset for creating `vX.Y.Z` | Restricts creating version tags to repository administrators. A tag starts the release workflow and is what Dependabot offers to users of the action, so no other credential with write access (the release App, a workflow's `GITHUB_TOKEN`) may add one. It is a separate ruleset so that its bypass does not extend to updating or deleting. |
| Tag ruleset for all other tags | Restricts creating any tag outside `v*` to repository administrators. Dependabot reads a bare version tag such as `1.9.9` as a release in the same series as `v1.0.0` and offers its commit to users that pin the action by SHA, so the credentials that cannot create a `v` tag must not be able to create one of these either. |
| Tag ruleset for the floating major tags | Restricts creating, updating and deleting `vX` tags to its bypass list, which should hold the release App only so that the `update-majorver` job is the one way to move them. The `GITHUB_TOKEN` is not on it. |

To set up the release App (an organization owner does this once):

1. Register a GitHub App owned by `lsst-sqre` named `run-nox-release`. Set the homepage URL to this repository, turn the webhook off, grant the repository permission "Contents: Read and write" and nothing else, and choose "Only on this account".
2. Install the App on `lsst-sqre` with only this repository selected.
3. Generate a private key for the App, then store the App's client ID and the key in the `release` environment:

   ```sh
   gh variable set RELEASE_APP_CLIENT_ID --repo lsst-sqre/run-nox --env release --body '<client ID>'
   gh secret set RELEASE_APP_PRIVATE_KEY --repo lsst-sqre/run-nox --env release < private-key.pem
   rm private-key.pem
   ```

4. Add the App to the bypass list of the "Major version tags" ruleset, and to no other ruleset.

To rotate the key, generate a new one in the App's settings, set the secret again and delete the old key there.
Do not use this App in another workflow or store its key anywhere else: whatever holds the key can move the major tag.
