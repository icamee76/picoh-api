# Picoh API

This is the control API for the Picoh robot.

## Features
- **Speech Synthesis**: Uses gTTS and mpg123 to speak. The audio gain is set to 200% for better clarity on small speakers.
- **Motor Control**: API endpoints to control Picoh's motors (Head, Eyes, Lips, etc.).
- **Animations**: Built-in animation loop to bring the robot to life.
- **Web Interface**: Simple static web interface for interaction.

## Setup
- Python 3.x
- Dependencies: flask, flask-cors, gTTS, playsound, picoh

## Usage
- Start the API: python3 main.py
- Endpoints:
    - POST /picoh/say: Send text for the robot to speak.
    - POST /picoh/move: Move individual motors.
    - POST /picoh/animation/start: Start the animation loop.
    - POST /picoh/animation/stop: Stop the animation loop.

## Git & Versioning
- This repository is tracked via Git.
- Audio amplification is hardcoded in main.py using mpg123 -g 200.
