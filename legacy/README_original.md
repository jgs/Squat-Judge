> Nota del 4/12/2026: este es el README del prototipo original (resumido), conservado solo como precedente. **No describe la aplicación actual**: para instalarla y usarla, ve al [README principal](../README.md). `demo_live.py`, `ga_optimizer.py`, `knowledge_base.py`, `cv_geometry.py` y `voice_trigger.py` ya no forman parte del proyecto; siguen en el historial de Git.

# Final Project: AI-Powered Biomechanical Squat Analysis

## Description

This project implements an advanced real-time biomechanical analysis system for squat validation using artificial intelligence, computer vision, and voice processing. The system detects form errors, provides immediate feedback, and recommends corrections based on biomechanical principles.

## Key Features

### 🚀 Real-Time Analysis
- Body pose detection using YOLOv8
- Biomechanical classification with LSTM model
- Analysis of angles and body proportions
- Automatic squat technique validation

### 🎯 Functionalities
- **Biomechanical Referee**: Live analysis with visual and audio feedback
- **Anatomical Architect**: Personalized recommendations based on body proportions
- **Competitive Ranking**: Comparison with powerlifting standards
- **Voice Interface**: Natural voice command control
- **Genetic Optimization**: Automatic model parameter improvement
  Note: The genetic algorithm module is used during model development and is not required for running the application.

### 📊 Biomechanical Analysis
- Knee valgus detection
- Torso lean measurement
- Symmetry and stability analysis
- Squat variant recommendations (high bar, low bar)

## System Requirements

- Python 3.10 (recommended)
- Compatible webcam
- Microphone for voice commands
- GPU recommended for better performance

## Installation and usage (removed)

The original installation and usage steps (`demo_live.py`, a Streamlit `app.py`, an `archive/` data folder) described a layout that no longer exists, so they have been removed from this file to avoid confusion. They remain in the Git history. To run the current application follow the main [README](../README.md); to open what is left of the prototype see [legacy/README.md](README.md).

## Technologies Used

- **Computer Vision**: OpenCV, YOLOv8
- **Artificial Intelligence**: TensorFlow/Keras, LSTM
- **Voice Processing**: pyttsx3, Custom NLP
- **Web Interface**: Streamlit
- **Optimization**: Genetic Algorithms
- **Expert System**: Custom biomechanical logic

---

**Note**: This system is an assistive tool and does not replace professional supervision from a qualified trainer. Always consult with a specialist before modifying your training technique.