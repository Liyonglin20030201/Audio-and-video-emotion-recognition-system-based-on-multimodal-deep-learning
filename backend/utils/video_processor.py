import cv2
import numpy as np
from PIL import Image
import torch
import torchvision.transforms as transforms
from typing import List, Tuple, Optional
import face_recognition
import os

class VideoProcessor:
    def __init__(self, target_size=(224, 224), frame_rate=30, max_frames=16):
        self.target_size = target_size
        self.frame_rate = frame_rate
        self.max_frames = max_frames
        
        self.transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize(target_size),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], 
                                std=[0.229, 0.224, 0.225])
        ])
        
    def load_video(self, video_path: str) -> Optional[cv2.VideoCapture]:
        if not os.path.exists(video_path):
            return None
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return None
        return cap
    
    def extract_frames(self, video_path: str, sample_interval: int = 1) -> List[np.ndarray]:
        cap = self.load_video(video_path)
        if cap is None:
            return []
        
        frames = []
        frame_count = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            if frame_count % sample_interval == 0:
                frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            
            frame_count += 1
            
            if len(frames) >= self.max_frames:
                break
        
        cap.release()
        return frames
    
    def extract_frames_uniform(self, video_path: str) -> List[np.ndarray]:
        cap = self.load_video(video_path)
        if cap is None:
            return []
        
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        if total_frames <= self.max_frames:
            indices = list(range(total_frames))
        else:
            indices = np.linspace(0, total_frames - 1, self.max_frames, dtype=int)
        
        frames = []
        for idx in indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ret, frame = cap.read()
            if ret:
                frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        
        cap.release()
        return frames
    
    def detect_face(self, frame: np.ndarray) -> Optional[Tuple[int, int, int, int]]:
        face_locations = face_recognition.face_locations(frame)
        
        if len(face_locations) == 0:
            h, w = frame.shape[:2]
            return (int(h*0.1), int(w*0.1), int(h*0.9), int(w*0.9))
        
        face_locations = sorted(face_locations, 
                                key=lambda x: (x[2]-x[0])*(x[3]-x[1]), 
                                reverse=True)
        
        return face_locations[0]
    
    def crop_face(self, frame: np.ndarray, face_location: Tuple[int, int, int, int]) -> np.ndarray:
        top, right, bottom, left = face_location
        
        padding = int((bottom - top) * 0.1)
        top = max(0, top - padding)
        left = max(0, left - padding)
        bottom = min(frame.shape[0], bottom + padding)
        right = min(frame.shape[1], right + padding)
        
        face = frame[top:bottom, left:right]
        return face
    
    def preprocess_frame(self, frame: np.ndarray) -> torch.Tensor:
        return self.transform(frame)
    
    def preprocess_frames(self, frames: List[np.ndarray]) -> torch.Tensor:
        processed = []
        for frame in frames:
            face_location = self.detect_face(frame)
            face = self.crop_face(frame, face_location)
            processed.append(self.preprocess_frame(face))
        
        return torch.stack(processed)
    
    def get_video_info(self, video_path: str) -> dict:
        cap = self.load_video(video_path)
        if cap is None:
            return {}
        
        info = {
            'fps': cap.get(cv2.CAP_PROP_FPS),
            'frame_count': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
            'width': int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            'height': int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            'duration': cap.get(cv2.CAP_PROP_FRAME_COUNT) / cap.get(cv2.CAP_PROP_FPS)
        }
        
        cap.release()
        return info
    
    def prepare_3dcnn_input(self, video_path: str) -> torch.Tensor:
        frames = self.extract_frames_uniform(video_path)
        
        while len(frames) < self.max_frames:
            frames.append(frames[-1].copy() if frames else np.zeros((224, 224, 3), dtype=np.uint8))
        
        processed_frames = []
        for frame in frames:
            face_location = self.detect_face(frame)
            face = self.crop_face(frame, face_location)
            face = cv2.resize(face, self.target_size)
            processed_frames.append(face)
        
        video_tensor = np.array(processed_frames)
        video_tensor = video_tensor.transpose(3, 0, 1, 2)
        video_tensor = torch.from_numpy(video_tensor).float() / 255.0
        
        mean = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1, 1)
        std = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1, 1)
        video_tensor = (video_tensor - mean) / std
        
        return video_tensor.unsqueeze(0)
    
    def prepare_cnn_input(self, video_path: str) -> torch.Tensor:
        frames = self.extract_frames_uniform(video_path)
        
        if not frames:
            return torch.zeros(1, 3, *self.target_size)
        
        key_frame = frames[len(frames) // 2]
        
        face_location = self.detect_face(key_frame)
        face = self.crop_face(key_frame, face_location)
        
        return self.preprocess_frame(face).unsqueeze(0)
