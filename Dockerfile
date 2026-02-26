# Stage 1: Build Frontend
FROM node:18-alpine as build-stage
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm install
COPY frontend/ ./
RUN npm run build

# Stage 2: Production Backend
FROM python:3.9-slim as production-stage
WORKDIR /app

# Install system dependencies if any (none for this project)
# RUN apt-get update && apt-get install -y ...

# Copy backend files
COPY backend/ /app/

# Copy built frontend assets to backend/dist
# The server.py is modified to serve files from ./dist
COPY --from=build-stage /app/frontend/dist /app/dist

# Expose port
ENV PORT=8000
EXPOSE 8000

# Run server
CMD ["python", "-u", "server.py"]
