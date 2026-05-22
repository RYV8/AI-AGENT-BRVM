FROM mcr.microsoft.com/playwright:v1.41.2-jammy

WORKDIR /workspace/frontend
ENV PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1

COPY package.json package-lock.json ./
RUN npm install

COPY . .

EXPOSE 3000
