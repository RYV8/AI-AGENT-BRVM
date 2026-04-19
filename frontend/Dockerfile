FROM node:22-alpine

WORKDIR /workspace/frontend

COPY package.json ./
RUN npm install

COPY . .

EXPOSE 3000
