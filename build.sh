#!/usr/bin/env bash
# Exit on error
set -o errexit

# --- 1. Install & Build Frontend ---
echo "Installing Frontend Dependencies..."
cd frontend
npm install

echo "Building Frontend..."
npm run build

# --- 2. Move Build Artifacts to Backend ---
echo "Moving Build Artifacts to Backend/dist..."
# Create backend/dist directory if it doesn't exist
mkdir -p ../backend/dist
# Clean previous build if any
rm -rf ../backend/dist/*
# Copy new build files
cp -r dist/* ../backend/dist/

# Go back to project root
cd ..

# --- 3. Install Backend Dependencies ---
echo "Installing Backend Dependencies..."
pip install -r backend/requirements.txt

echo "Build Completed Successfully!"
