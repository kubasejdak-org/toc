# Environments

Every way to run TOC with Docker has its own folder here, with a `compose.yaml` and a `.env.example`. Pick one; the
first lines of its `compose.yaml` say what it is for. Nothing else in the repository configures how TOC runs.

| Setup                    | Use it to ...                                               | Sign-in                     |
| ------------------------ | ----------------------------------------------------------- | --------------------------- |
| [`dev`](dev/README.md)   | try your working copy as the real image, locally            | none (development bypass)   |
| [`prod`](prod/README.md) | run on the server: pinned image, optional Cloudflare tunnel | Cloudflare Access (planned) |
| _(no Docker)_            | hot reload while coding: `just dev` in the devcontainer     | none (development bypass)   |

`common/` holds what the local setups share. It is not a setup.

```sh
just up dev      # build and start; creates environments/dev/.env from .env.example
just logs dev    # follow the logs
just down dev    # stop
```

- Settings of a setup live only in `environments/<setup>/.env` (git-ignored); `.env.example` lists them all.
- Each setup has its own Compose project and, for `dev`, its own workspace in `data/dev/`.
- `prod` is run by `docker compose` on the server, not by `just`.
