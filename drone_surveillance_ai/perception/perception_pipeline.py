import cv2
import torch
from perception.action_model import ActionClassifier
from torchvision import transforms

class PerceptionPipeline:
    def __init__(self, device="cuda"):
        self.device = device
        self.model = ActionClassifier(num_classes=4).to(self.device)
        self.model.eval()  # for inference

        self.transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize((224,224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485,0.456,0.406],
                                 std=[0.229,0.224,0.225])
        ])

        # Map class indices to action labels
        self.class_map = {0:"standing", 1:"walking", 2:"talking", 3:"fighting"}

    def predict_actions(self, frame, detections):
        crops = []
        valid_dets = []
        for det in detections:
            x1,y1,x2,y2 = map(int, det["bbox"])
            crop = frame[y1:y2, x1:x2]
            if crop.size == 0:
                continue
            crops.append(self.transform(crop))
            valid_dets.append(det)
    
        if not crops:
            return ["unknown"]*len(detections)
    
        batch = torch.stack(crops).to(self.device).half()
    
        with torch.no_grad():
            preds = self.model(batch)
            action_idxs = preds.argmax(dim=1).cpu().tolist()
    
        actions = [self.class_map[idx] for idx in action_idxs]
    
        # assign actions back to valid detections
        for det, act in zip(valid_dets, actions):
            det["action"] = act
    
        # assign 'unknown' to any skipped detections
        for det in detections:
            if "action" not in det:
                det["action"] = "unknown"
    
        return [det["action"] for det in detections]