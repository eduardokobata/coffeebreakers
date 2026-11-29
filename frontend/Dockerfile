FROM node:20-alpine

# Usuário "node" (uid 1000) para que arquivos gerados no volume (package-lock.json)
# não fiquem com dono root no host.
WORKDIR /app
RUN mkdir -p /app/node_modules && chown -R node:node /app
USER node

COPY --chown=node:node package*.json ./
RUN npm install --no-audit --no-fund
COPY --chown=node:node . .

EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
