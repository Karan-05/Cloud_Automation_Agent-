FROM node:20-bookworm AS builder

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .

RUN mkdir -p public

RUN npm run build

FROM node:20-bookworm-slim AS runner

WORKDIR /app

ENV NODE_ENV=production \
	PORT=3000

RUN npm install -g serve

COPY --from=builder /app/out ./out

EXPOSE 3000

USER node

CMD ["serve", "-s", "out", "-l", "3000"]
