# Setup `dev`

TOC built from your working copy as the production image, without Cloudflare Access: the development authentication
bypass is on. Use it to try the real image locally; for coding use `just dev` (hot reload) in the devcontainer.

```sh
just up dev      # build and start; creates .env from .env.example on first use
just logs dev
just down dev
```

Open <http://localhost:8080>. The workspace (Markdown, YAML, index) is `data/dev/`; delete it to start from scratch.

> [!WARNING]
>
> Never expose this setup beyond localhost: it has no authentication.
