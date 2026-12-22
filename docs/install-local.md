# Install from the local Forgejo

## What this page is

!!! warning "Local installation, not for public users"
    This page is for the maintainer's own workstation. The public package is on PyPI
    (`pip install tesserae-el`, see [Overview](index.md#install)). The packages and releases below
    live on the local Forgejo server and need a login. In a browser the server is
    `http://forgejo.home.arpa`; the commands use its address, `192.168.4.202:3000`, on purpose (see
    the troubleshooting table).

TEL has no dependencies and no command line, so there is no chain to install and nothing to start:
one package, `tesserae-el`, imported as `tess_el`. This page uses `uv` only.

Last checked: 2026-12-21 with uv 0.13.0, Python 3.14.10, tesserae-el release 0.2.0 and dev build
0.2.1.dev3.

## One-time setup

**1. A token.** In Forgejo: *Settings, Applications, Generate new token*, with the scopes
`read:package` **and** `read:repository`. One token serves the registry and the release files.

**2. `~/.netrc`.** The file may be missing or empty today. Add one line (never put the token in a
page, a script or your shell history; use an editor):

```text
machine 192.168.4.202 login <your-forgejo-user> password <token>
```

```sh
chmod 600 ~/.netrc
echo "NETRC=[$NETRC]"     # must print NETRC=[]: a stray NETRC variable breaks the lookup
```

**3. A virtual environment** for the tesserae libraries, in one place of your own, never `~/.venv`
in the home directory and never the global environment. The path below is the maintainer's layout,
written as an example: use your own, and set it once in each terminal (the commands on this page
use `$VENV`):

```sh
VENV=/home/phil/Projects/pyDev/pyEnvs/tesserae-venv
uv venv --python 3.14+gil "$VENV"
```

`3.14+gil` is the normal build with the GIL. Plain `3.14` may pick the free-threaded build, and
packages with compiled parts then fail with `has no wheels with a free-threading compatible ABI tag`.
TEL itself is pure Python and would run there, but use `3.14+gil` everywhere.

## Install a tagged release

Releases, with their wheel and source archive, are listed at
`http://forgejo.home.arpa/phil/tess-el/releases`. Download the wheel and install the file:

```sh
cd /tmp
curl -fL --netrc -O http://192.168.4.202:3000/phil/tess-el/releases/download/v0.2.0/tesserae_el-0.2.0-py3-none-any.whl
uv pip install --python "$VENV/bin/python" ./tesserae_el-0.2.0-py3-none-any.whl
```

## Install the latest dev build

One command; TEL needs nothing else from the registry:

```sh
uv pip install --python "$VENV/bin/python" \
    --allow-insecure-host 192.168.4.202 --prerelease allow --index-strategy unsafe-best-match \
    --index http://192.168.4.202:3000/api/packages/tesserae/pypi/simple tesserae-el
```

To install one exact build, download its wheel and install the file as above:

```sh
curl -fL --netrc -O http://192.168.4.202:3000/api/packages/tesserae/pypi/files/tesserae-el/0.2.1.dev3/tesserae_el-0.2.1.dev3-py3-none-any.whl
```

## Check what you got

```sh
"$VENV/bin/python" -c "import importlib.metadata as m, tess_el; print(m.version('tesserae-el'), tess_el.__version__)"
```

A dev build prints its own version twice (for example `0.2.1.dev3 0.2.1.dev3`); a release prints
`0.2.0 0.2.0`.

The newest published version: the registry's package list in the browser,
`http://forgejo.home.arpa/phil/-/packages`, or in a terminal:

```sh
curl -s --netrc http://192.168.4.202:3000/api/packages/tesserae/pypi/simple/tesserae-el/ \
    | grep -o 'tesserae_el-[^"#<]*whl' | sort -u
```

## First run

A library: one line shows that it works.

```sh
"$VENV/bin/python" -c "import tess_el; print(tess_el.compile_expression('1 + 2', language='0.1').evaluate(tess_el.MapScope({})))"
```

It prints `3`. The [examples](examples.md) go further.

## Upgrade

Run the install command of the dev build again with `--upgrade` added (uv then takes the newest dev
build), or install a newer wheel file over the old one. A published dev version can never be
overwritten, so every new dev build has a new `N` (`0.2.1.dev3`, then `0.2.1.dev4`, and so on).

## Go back to PyPI

```sh
uv pip uninstall --python "$VENV/bin/python" tesserae-el
uv pip install --python "$VENV/bin/python" tesserae-el
```

The second command has no local index and no `--prerelease allow`, so it installs the PyPI release.
To remove the whole environment, check the path first and then use it in full, never a relative
path or a variable that might be empty:

```sh
echo "$VENV"        # must print an absolute path ending in /tesserae-venv
case "$VENV" in /*/tesserae-venv) ls "$VENV/bin/python" && rm -r "$VENV" ;; esac
```

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `has no wheels with a free-threading compatible ABI tag` | The venv is the free-threaded Python. Create it with `uv venv --python 3.14+gil`. |
| `401 Unauthorized` from the index, or `could not be queried due to a lack of valid authentication credentials` | The token or `.netrc` line is missing or wrong, the token has only `read:repository`, or `NETRC` is set (`echo "NETRC=[$NETRC]"` must be empty; `unset NETRC`). |
| `401 Unauthorized` for a file after the index worked | The index was given by name. The registry links its files on the server's address, and uv sends the login only to the host of the index URL. Use the address form of the index URL everywhere (as on this page): one host, one `.netrc` line. |
| `403` on a release file, and a downloaded file of 18 bytes called `scopedAccessCheck` | The token has only `read:package`. Add `read:repository`. |
| Only the PyPI release (0.2.0) is installed, no dev build | The dev build was not seen: uv stopped at the first index that has the package. Keep `--index-strategy unsafe-best-match` and `--prerelease allow` in the command. (With uv 0.13.0, a registry that holds only dev builds of the package gave the dev build even without them; keep them anyway, they cost nothing.) |
| An error about an insecure host or `http` | The server speaks plain HTTP: keep `--allow-insecure-host 192.168.4.202`. (uv 0.13.0 also installed without it in one test; older uv stops.) |
| `git push` answers 403 while a `NETRC` variable is set | The variable also breaks git's own `.netrc` lookup. `unset NETRC`. |
| pip | Not covered: use uv. (In one test pip with `--trusted-host` and the same `.netrc` also installed the build, but this page does not rely on it.) |
| Publishing a dev version again fails | A published version can never be overwritten: use a new `N`. |

## For maintainers: publish a dev build

A dev build comes from `main` through the manual workflow `dev-publish.yml`: *Actions, Dev publish,
Run workflow* with a version `X.Y.Z.devN` on the current minor line (patch free; count `N` up), or
`fj actions dispatch dev-publish.yml main -r phil/tess-el -I version=0.2.1.devN`. It never creates a
tag and never publishes to PyPI. Then check the install on a clean venv as above and the version
list under "Check what you got".
