
---
library_name: pytorch
tags:
  - pytorch
  - computer-vision
  - gesture-recognition
  - robotics
  - cnn
license: mit
---

# GestureBot CNN V5

A custom-trained CNN for recognizing six hand gestures
and translating them into commands for a simulated robot.

## Gesture classes

| Gesture | Meaning |
|---|---|
| stop | Open palm |
| backward | Fist |
| forward | One raised finger |
| left | Two raised fingers |
| right | Three raised fingers |
| neutral | No hand detected |

## Model details

- Architecture: Custom GestureCNN
- Framework: PyTorch
- Input: 128 × 128 RGB
- Number of classes: 6
- Checkpoint: gesture_cnn_v5.pth

## Dataset

- Total images: 6,600
- Training: 4,200
- Validation: 1,800
- Testing: 600
- Training sessions: 7
- Validation sessions: 3
- Test sessions: 1

Images were collected manually across different
recording conditions within a hostel-room environment.

## Evaluation

Tested on an unseen recording session.

- Test accuracy: 60.50%
- Test images: 600

| Class | Precision | Recall | F1 |
|---|---:|---:|---:|
| STOP | 0.56 | 0.89 | 0.68 |
| BACKWARD | 0.89 | 0.68 | 0.77 |
| FORWARD | 0.56 | 0.56 | 0.56 |
| LEFT | 0.35 | 0.27 | 0.30 |
| RIGHT | 0.29 | 0.24 | 0.26 |
| NEUTRAL | 0.96 | 0.99 | 0.98 |

## Limitations

- Performance across completely different physical
  environments has not yet been established.
- LEFT and RIGHT recognition require improvement.
- This model is experimental and is not certified
  for controlling physical robots.

## Project

GestureBot — Vision-Controlled Robot Command
and Simulation System.
