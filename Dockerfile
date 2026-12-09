# AutoLink application image: the Express API, which also serves the built React client.
# The Jenkins Build stage runs "npm run build" first, so apps/client/dist already exists.
FROM node:24-slim

ENV NODE_ENV=production \
    PORT=4000 \
    UPLOAD_DIR=/app/uploads

WORKDIR /app

# 1. Production dependencies only. The package files are copied first, so Docker reuses
#    this layer when only the source code changed.
COPY package.json package-lock.json ./
COPY apps/server/package.json apps/server/
COPY apps/client/package.json apps/client/
COPY packages/shared/package.json packages/shared/
RUN npm ci --omit=dev --no-audit --no-fund && npm cache clean --force

# 2. Server code, shared rules, migrations and the client built by Jenkins.
COPY packages/shared packages/shared
COPY apps/server/src apps/server/src
COPY db/migrations db/migrations
COPY scripts scripts
COPY apps/client/dist apps/client/dist

# 3. Uploaded photos live on a volume; run as the unprivileged "node" user.
RUN mkdir -p /app/uploads && chown -R node:node /app/uploads
USER node

EXPOSE 4000

# Create or update the database tables, then start the server.
CMD ["sh", "-c", "node scripts/db-migrate.js up && exec node apps/server/src/index.js"]
