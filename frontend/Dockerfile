FROM node:24-alpine AS build

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

ARG API_URL=http://localhost:8000
ENV API_URL=${API_URL}

RUN node -e "const fs = require('node:fs'); const file = 'src/environments/environment.ts'; const source = fs.readFileSync(file, 'utf8'); fs.writeFileSync(file, source.replace(/apiUrl: '[^']*'/, 'apiUrl: ' + JSON.stringify(process.env.API_URL))); " \
    && npm run build -- --configuration=production

FROM nginx:alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist/frontend/browser /usr/share/nginx/html

EXPOSE 80
