import torch
import torch.nn as nn

class GestureCNN(nn.Module):
    def __init__(self, num_classes: int = 6):
        super().__init__()

        self.features = nn.Sequential(
            # Conv2d : Extract visual features from images
            # Batchnorm2d : Stabilize training
            # ReLu : Introduce non linearity activation function
            # MaxPool2d: reduce spatial dimensions
            # AdaptiveAvgPool2d : Produce a fixed size feature representation
            # Dropout : Reduce overfitting
            # Linear : Classify extracted features

            # Input   3 x 128 x 128
            nn.Conv2d(3, 32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
            # 32 x 64 x 64

            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
            # 64 x 32 x 32

            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
            # 128 x 16 x 16

            nn.Conv2d(128, 256, kernel_size=3, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),

            nn.AdaptiveAvgPool2d((4 ,4)),
            # 256 x 4 x 4
        )

        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Dropout(0.3),
            nn.Linear(256*4*4, 128),
            nn.ReLU(inplace=True),
            nn.Dropout(0.2),
            nn.Linear(128, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.features(x)
        x = self.classifier(x)
        return x

if __name__ == "__main__":
    model = GestureCNN()
    sample = torch.randn(2, 3, 128, 128)
    output = model(sample)

    print(f"Input shape:  {tuple(sample.shape)}")
    print(f"Output shape: {tuple(output.shape)}")
    print(f"Parameters:   {sum(p.numel() for p in model.parameters()):,}")