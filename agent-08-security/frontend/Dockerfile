FROM node:20-slim AS deps
WORKDIR /app
COPY package.json ./
RUN npm install
COPY vite.config.ts tsconfig.json tailwind.config.js postcss.config.js ./

FROM deps AS build
WORKDIR /app
COPY . .
ARG VITE_API_BASE_URL=http://localhost:8082
ARG VITE_WS_BASE_URL=ws://localhost:8082
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
ENV VITE_WS_BASE_URL=$VITE_WS_BASE_URL
RUN npm run build

FROM node:20-slim AS runtime
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY --from=build /app/dist ./dist
COPY package.json vite.config.ts ./
EXPOSE 3000
CMD ["npm", "run", "preview", "--", "--host", "0.0.0.0", "--port", "3000"]
