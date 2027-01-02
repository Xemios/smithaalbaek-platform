# syntax=docker/dockerfile:1

# ---- Stage 1: build the static SPA ----
FROM node:26-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build

# ---- Stage 2: hardened, unprivileged static server ----
FROM nginxinc/nginx-unprivileged:1.27-alpine
LABEL org.opencontainers.image.title="smithaalbaek-ops-hub-ui" \
      org.opencontainers.image.source="https://github.com/Xemios/smithaalbaek-platform"
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY security-headers.conf /etc/nginx/security-headers.conf
COPY --from=build /app/dist /usr/share/nginx/html
# Run with: --read-only --tmpfs /tmp --tmpfs /var/cache/nginx --cap-drop ALL
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -qO- http://127.0.0.1:8080/ui-health | grep -q ok || exit 1
