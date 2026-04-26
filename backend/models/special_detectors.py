import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np

class FakeSmileDetector(nn.Module):
    def __init__(self, feature_dim=512, hidden_dim=256, dropout=0.5):
        super(FakeSmileDetector, self).__init__()
        
        self.smile_feature_extractor = nn.Sequential(
            nn.Linear(feature_dim, hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.BatchNorm1d(hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout)
        )
        
        self.temporal_consistency = nn.LSTM(
            input_size=hidden_dim // 2,
            hidden_size=hidden_dim // 4,
            num_layers=2,
            batch_first=True,
            bidirectional=True
        )
        
        self.muscle_activation_analyzer = nn.Sequential(
            nn.Linear(feature_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, hidden_dim // 4),
            nn.Sigmoid()
        )
        
        self.classifier = nn.Sequential(
            nn.Linear((hidden_dim // 2) + (hidden_dim // 2) + (hidden_dim // 4), 
            hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.BatchNorm1d(hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, 2)
        )
        
    def forward(self, visual_features, audio_features=None, temporal_features=None):
        batch_size = visual_features.size(0)
        
        smile_features = self.smile_feature_extractor(visual_features)
        
        if temporal_features is not None:
            temporal_features = temporal_features.unsqueeze(0) if temporal_features.dim() == 2 else temporal_features
            lstm_out, _ = self.temporal_consistency(temporal_features)
            temporal_out = lstm_out[:, -1, :] if lstm_out.dim() == 3 else lstm_out
        else:
            temporal_out = torch.zeros(batch_size, 128).to(visual_features.device)
        
        muscle_activation = self.muscle_activation_analyzer(visual_features)
        
        combined = torch.cat([smile_features, temporal_out, muscle_activation], dim=-1)
        
        output = self.classifier(combined)
        
        probabilities = F.softmax(output, dim=-1)
        
        return {
            'logits': output,
            'probabilities': probabilities,
            'smile_features': smile_features,
            'muscle_activation': muscle_activation
        }
    
    def detect(self, visual_features, threshold=0.5):
        with torch.no_grad():
            output = self.forward(visual_features)
            probabilities = output['probabilities']
            predictions = (probabilities[:, 1] > threshold).float()
            
            fake_smile_prob = probabilities[:, 1].cpu().numpy()
            genuine_smile_prob = probabilities[:, 0].cpu().numpy()
            
            results = []
            for i in range(len(predictions)):
                results.append({
                    'is_fake_smile': bool(predictions[i].item() == 1),
                    'fake_smile_confidence': float(fake_smile_prob[i]),
                    'genuine_smile_confidence': float(genuine_smile_prob[i]),
                    'confidence': float(max(fake_smile_prob[i], genuine_smile_prob[i]))
                })
            
            return results, output

class SuppressedEmotionDetector(nn.Module):
    def __init__(self, feature_dim=512, hidden_dim=256, num_emotions=8, dropout=0.5):
        super(SuppressedEmotionDetector, self).__init__()
        
        self.emotion_conflict_analyzer = nn.Sequential(
            nn.Linear(feature_dim * 2, hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.BatchNorm1d(hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout)
        )
        
        self.microexpression_detector = nn.Sequential(
            nn.Linear(feature_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, hidden_dim // 4),
            nn.Sigmoid()
        )
        
        self.voice_tension_analyzer = nn.Sequential(
            nn.Linear(feature_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, hidden_dim // 4),
            nn.Sigmoid()
        )
        
        self.context_analyzer = nn.Sequential(
            nn.Linear(num_emotions, hidden_dim // 4),
            nn.ReLU()
        )
        
        self.classifier = nn.Sequential(
            nn.Linear((hidden_dim // 2) + (hidden_dim // 4) * 3 + (hidden_dim // 4), hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.BatchNorm1d(hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, 2)
        )
        
        self.suppressed_emotion_classifier = nn.Sequential(
            nn.Linear((hidden_dim // 2) + (hidden_dim // 4) * 3 + (hidden_dim // 4), hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, num_emotions)
        )
        
    def forward(self, visual_features, audio_features, emotion_probabilities=None):
        batch_size = visual_features.size(0)
        
        cross_modal = torch.cat([visual_features, audio_features], dim=-1)
        emotion_conflict = self.emotion_conflict_analyzer(cross_modal)
        
        microexpression = self.microexpression_detector(visual_features)
        
        voice_tension = self.voice_tension_analyzer(audio_features)
        
        if emotion_probabilities is not None:
            context = self.context_analyzer(emotion_probabilities)
        else:
            context = torch.zeros(batch_size, 64).to(visual_features.device)
        
        combined = torch.cat([emotion_conflict, microexpression, voice_tension, context], dim=-1)
        
        suppression_output = self.classifier(combined)
        suppression_probabilities = F.softmax(suppression_output, dim=-1)
        
        suppressed_emotion = self.suppressed_emotion_classifier(combined)
        suppressed_emotion_prob = F.softmax(suppressed_emotion, dim=-1)
        
        return {
            'suppression_logits': suppression_output,
            'suppression_probabilities': suppression_probabilities,
            'suppressed_emotion_logits': suppressed_emotion,
            'suppressed_emotion_probabilities': suppressed_emotion_prob,
            'emotion_conflict': emotion_conflict,
            'microexpression': microexpression,
            'voice_tension': voice_tension
        }
    
    def detect(self, visual_features, audio_features, emotion_probabilities=None, threshold=0.5):
        with torch.no_grad():
            output = self.forward(visual_features, audio_features, emotion_probabilities)
            suppression_prob = output['suppression_probabilities']
            predictions = (suppression_prob[:, 1] > threshold).float()
            
            suppressed_emotion_prob = output['suppressed_emotion_probabilities']
            suppressed_emotion_pred = torch.argmax(suppressed_emotion_prob, dim=-1)
            
            results = []
            for i in range(len(predictions)):
                results.append({
                    'is_suppressed': bool(predictions[i].item() == 1),
                    'suppression_confidence': float(suppression_prob[i, 1].item()),
                    'non_suppression_confidence': float(suppression_prob[i, 0].item()),
                    'suppressed_emotion': int(suppressed_emotion_pred[i].item()),
                    'suppressed_emotion_confidence': float(suppressed_emotion_prob[i, suppressed_emotion_pred[i]].item()),
                    'all_emotion_probabilities': suppressed_emotion_prob[i].cpu().numpy().tolist()
                })
            
            return results, output
