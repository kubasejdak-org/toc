FROM kubasejdak/python:3.14-26.04

# Settings.
ARG PLAYWRIGHT_VERSION=1.65.1
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright
ENV UV_LINK_MODE=copy

RUN sudo apt update && \
    \
    # Install node, npm and just.
    sudo apt install -y just nodejs npm && \
    \
    # Install Playwright browser with its system dependencies (version must match e2e/package.json).
    sudo env PLAYWRIGHT_BROWSERS_PATH=${PLAYWRIGHT_BROWSERS_PATH} \
        npx --yes playwright@${PLAYWRIGHT_VERSION} install --with-deps chromium && \
    sudo chmod -R a+rX ${PLAYWRIGHT_BROWSERS_PATH} && \
    \
    # Cleanup image.
    sudo apt autoremove -y && \
    sudo apt clean && \
    sudo rm -rf /var/lib/apt/lists/*
