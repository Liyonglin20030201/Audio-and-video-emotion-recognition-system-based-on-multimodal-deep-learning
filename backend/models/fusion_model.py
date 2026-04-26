import torch
import torch.nn as nn
import torch.nn.functional as F
import math

class CrossModalAttention(nn.Module):
    def __init__(self, visual_dim=512, audio_dim=512, hidden_dim=256, num_heads=8):
        super(CrossModalAttention, self).__init__()
        
        self.hidden_dim = hidden_dim
        self.num_heads = num_heads
        self.head_dim = hidden_dim // num_heads
        
        self.visual_proj = nn.Linear(visual_dim, hidden_dim)
        self.audio_proj = nn.Linear(audio_dim, hidden_dim)
        
        self.query_proj = nn.Linear(hidden_dim, hidden_dim)
        self.key_proj = nn.Linear(hidden_dim, hidden_dim)
        self.value_proj = nn.Linear(hidden_dim, hidden_dim)
        
        self.scale = math.sqrt(self.head_dim)
        
        self.attention_visual = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.Tanh(),
            nn.Linear(hidden_dim // 2, 1)
        )
        
        self.attention_audio = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.Tanh(),
            nn.Linear(hidden_dim // 2, 1)
        )
        
    def cross_attention(self, query, key, value):
        batch_size = query.size(0)
        
        Q = self.query_proj(query).view(batch_size, -1, self.num_heads, self.head_dim).transpose(1, 2)
        K = self.key_proj(key).view(batch_size, -1, self.num_heads, self.head_dim).transpose(1, 2)
        V = self.value_proj(value).view(batch_size, -1, self.num_heads, self.head_dim).transpose(1, 2)
        
        attention_scores = torch.matmul(Q, K.transpose(-2, -1)) / self.scale
        attention_weights = F.softmax(attention_scores, dim=-1)
        
        out = torch.matmul(attention_weights, V)
        out = out.transpose(1, 2).contiguous().view(batch_size, -1, self.hidden_dim)
        
        return out, attention_weights
    
    def forward(self, visual_features, audio_features):
        batch_size = visual_features.size(0)
        
        visual_proj = self.visual_proj(visual_features).view(batch_size, -1, self.hidden_dim)
        audio_proj = self.audio_proj(audio_features).view(batch_size, -1, self.hidden_dim)
        
        visual_attended, va_weights = self.cross_attention(visual_proj, audio_proj, audio_proj)
        audio_attended, aa_weights = self.cross_attention(audio_proj, visual_proj, visual_proj)
        
        visual_attended = visual_attended.squeeze(1) if visual_attended.dim() > 2 else visual_attended
        audio_attended = audio_attended.squeeze(1) if audio_attended.dim() > 2 else audio_attended
        
        visual_weights = F.softmax(self.attention_visual(visual_proj.squeeze(1)), dim=0)
        audio_weights = F.softmax(self.attention_audio(audio_proj.squeeze(1)), dim=0)
        
        weighted_visual = visual_attended * visual_weights
        weighted_audio = audio_attended * audio_weights
        
        return {
            'visual_attended': weighted_visual,
            'audio_attended': weighted_audio,
            'visual_attention_weights': va_weights,
            'audio_attention_weights': aa_weights,
            'modal_visual_weight': visual_weights,
            'modal_audio_weight': audio_weights
        }

class FeatureFusion(nn.Module):
    def __init__(self, visual_dim=512, audio_dim=512, hidden_dim=512, 
                 num_classes=8, dropout=0.5):
        super(FeatureFusion, self).__init__()
        
        self.cross_attention = CrossModalAttention(
            visual_dim=visual_dim,
            audio_dim=audio_dim,
            hidden_dim=256,
            num_heads=8
        )
        
        self.fusion_type = 'concatenate'
        
        self.concat_fusion = nn.Sequential(
            nn.Linear(visual_dim + audio_dim, hidden_dim * 2),
            nn.BatchNorm1d(hidden_dim * 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout)
        )
        
        self.add_fusion = nn.Sequential(
            nn.Linear(max(visual_dim, audio_dim), hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout)
        )
        
        self.multiply_fusion = nn.Sequential(
            nn.Linear(min(visual_dim, audio_dim), hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout)
        )
        
        self.gated_fusion = nn.Sequential(
            nn.Linear(visual_dim + audio_dim, hidden_dim * 2),
            nn.Sigmoid()
        )
        self.gated_transform = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.ReLU()
        )
        
        self.classifier = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, num_classes)
        )
        
    def forward(self, visual_features, audio_features, return_attention=False):
        attention_output = self.cross_attention(visual_features, audio_features)
        
        visual_attended = attention_output['visual_attended']
        audio_attended = attention_output['audio_attended']
        
        concat_features = torch.cat([visual_features, audio_features], dim=-1)
        fusion_features = self.concat_fusion(concat_features)
        
        emotions = self.classifier(fusion_features)
        
        output = {
            'emotions': emotions,
            'fusion_features': fusion_features,
            'visual_features': visual_features,
            'audio_features': audio_features,
            'visual_attended': visual_attended,
            'audio_attended': audio_attended
        }
        
        if return_attention:
            output['visual_attention_weights'] = attention_output['visual_attention_weights']
            output['audio_attention_weights'] = attention_output['audio_attention_weights']
            output['modal_visual_weight'] = attention_output['modal_visual_weight']
            output['modal_audio_weight'] = attention_output['modal_audio_weight']
        
        return output
    
    def predict(self, visual_features, audio_features):
        with torch.no_grad():
            output = self.forward(visual_features, audio_features, return_attention=True)
            emotions = output['emotions']
            predictions = torch.argmax(emotions, dim=-1)
            probabilities = F.softmax(emotions, dim=-1)
            
            return {
                'predictions': predictions,
                'probabilities': probabilities,
                **output
            }
