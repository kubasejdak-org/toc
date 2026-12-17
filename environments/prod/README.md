# Setup `prod`

The server deployment on the Linux host. It is not started with `just`.

1. Create the data directory and make it writable for user ID 1000: `sudo install -d -o 1000 -g 1000 /srv/toc/data`.
2. Copy `compose.yaml` and `.env.example` (as `.env`) to the server; set `TOC_IMAGE` to a pinned version and
   `TOC_DATA_DIR`.
3. `docker compose up -d`; add `--profile tunnel` and `CLOUDFLARE_TUNNEL_TOKEN` to run `cloudflared`.

> [!IMPORTANT]
>
> Cloudflare Access verification is not implemented yet (Milestone 4). Until then the backend denies every API request,
> so the UI shows "Backend unavailable". Back up `TOC_DATA_DIR`; roll back an upgrade as described in the main README.
