# Multi-stage:
#   dev   - React dev server + full toolchain (docker-compose.yml, tests, lint)
#   build - production bundle
#   prod  - static bundle served by nginx (docker-compose.prod.yml)
# The last stage is the default, so docker-compose.yml pins `target: dev`.

FROM node:18-alpine AS dev

WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm ci --no-audit --no-fund

# Copy application code
COPY . .

EXPOSE 3000

# Start development server
CMD ["npm", "start"]


FROM dev AS build

# CRA inlines REACT_APP_* into the bundle at build time. This is the API URL the
# *browser* calls, so it must be reachable from the user's machine.
ARG REACT_APP_API_URL=http://localhost:8000
ENV REACT_APP_API_URL=$REACT_APP_API_URL

RUN CI=true npm run build


FROM nginx:1.27-alpine AS prod

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/build /usr/share/nginx/html

EXPOSE 80
