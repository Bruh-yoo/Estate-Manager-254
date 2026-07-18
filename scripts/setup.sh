#!/bin/bash
# Setup script for Estate Manager development environment

set -e

echo "Setting up Estate Manager development environment..."

# Create .env file from example
if [ ! -f .env ]; then
    echo "Creating .env file from .env.example..."
    cp .env.example .env
fi

# Create database directory
mkdir -p database/migrations
mkdir -p database/init

# Install backend dependencies
echo "Installing backend dependencies..."
cd backend
pip install poetry
poetry install

# Install frontend dependencies
echo "Installing frontend dependencies..."
cd ../frontend
npm install

# Install mobile dependencies
echo "Installing mobile dependencies..."
cd ../mobile
npm install

# Return to root
cd ..

echo "Setup complete! Run 'docker-compose up -d' to start the services."