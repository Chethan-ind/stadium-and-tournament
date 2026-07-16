FROM node:20-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

# Vite inlines VITE_* variables into the JS bundle at BUILD time, not runtime.
# It must be passed as a build ARG (docker build --build-arg / docker-compose
# build.args), not as a container `environment:` entry — that would be too
# late, since by then the static bundle is already compiled.
ARG VITE_API_BASE_URL
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}

COPY . .
RUN npm run build

FROM node:20-slim
WORKDIR /app
RUN npm install -g serve
COPY --from=build /app/dist ./dist

ENV PORT=5173
EXPOSE 5173

# Shell form so ${PORT} expands at container start.
CMD serve -s dist -l ${PORT}
