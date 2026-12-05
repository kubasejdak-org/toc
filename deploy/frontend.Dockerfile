FROM kubasejdak/node:22-26.04 AS build

# nvm activates node only under bash, not under the default sh.
SHELL ["/bin/bash", "-c"]

# Create build directory.
RUN mkdir /home/ubuntu/frontend
WORKDIR /home/ubuntu/frontend

# Install dependencies (separate layer, so source changes do not reinstall them).
COPY --chown=ubuntu:ubuntu frontend/package.json frontend/package-lock.json ./
RUN . ~/.nvm/nvm.sh && \
    npm ci --no-audit

# Build application.
COPY --chown=ubuntu:ubuntu frontend/ ./
RUN . ~/.nvm/nvm.sh && \
    npm run build

# Runtime: static files only.
FROM nginx:stable-alpine

COPY deploy/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /home/ubuntu/frontend/dist /usr/share/nginx/html

EXPOSE 80
