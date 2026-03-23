import torch
import torch.nn as nn
import torchvision.models as models
import torch.nn.functional as F

class ActionClassifier(nn.Module):
    def __init__(self, num_classes=4, pretrained=True):
        super(ActionClassifier, self).__init__()
        self.backbone = models.mobilenet_v2(pretrained=pretrained).features
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.fc = nn.Linear(1280, num_classes)

    def forward(self, x):
        x = self.backbone(x)
        x = self.pool(x).view(x.size(0), -1)
        x = self.fc(x)
        return F.log_softmax(x, dim=1)