import torch
import torch.nn as nn
import torch.nn.functional as F
import math

class PositionalEncoding(nn.Module):
    def __init__(self, d_model, max_len=5000, dropout=0.1):
        super(PositionalEncoding, self).__init__()
        self.dropout = nn.Dropout(p=dropout)
        
        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, d_model, 2).float() * (-math.log(10000.0) / d_model))
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        pe = pe.unsqueeze(0).transpose(0, 1)
        self.register_buffer('pe', pe)
        
    def forward(self, x):
        x = x + self.pe[:x.size(0), :]
        return self.dropout(x)

class TransformerModel(nn.Module):
    def __init__(self, input_size=128, d_model=256, nhead=8, 
                 num_encoder_layers=4, dim_feedforward=1024, 
                 num_classes=8, feature_dim=512, dropout=0.1):
        super(TransformerModel, self).__init__()
        
        self.d_model = d_model
        
        self.input_projection = nn.Linear(input_size, d_model)
        
        self.pos_encoder = PositionalEncoding(d_model, dropout=dropout)
        
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=nhead,
            dim_feedforward=dim_feedforward,
            dropout=dropout,
            batch_first=True
        )
        self.transformer_encoder = nn.TransformerEncoder(encoder_layer, num_layers=num_encoder_layers)
        
        self.pooling = nn.AdaptiveAvgPool1d(1)
        
        self.fc = nn.Sequential(
            nn.Linear(d_model, 512),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(512, feature_dim),
            nn.ReLU()
        )
        
        self.emotion_classifier = nn.Linear(feature_dim, num_classes)
        
    def forward(self, x, return_features=False, return_attention=False):
        batch_size, seq_len, feature_dim = x.size()
        
        x = self.input_projection(x) * math.sqrt(self.d_model)
        x = self.pos_encoder(x)
        
        if return_attention:
            attention_weights = []
            x_encoded = x
            for layer in self.transformer_encoder.layers:
                attn_output, attn_weight = layer.self_attn(x_encoded, x_encoded, x_encoded)
                attention_weights.append(attn_weight)
                x_encoded = layer.dropout(attn_output) + x_encoded
                x_encoded = layer.norm1(x_encoded)
                ff_output = layer.linear2(layer.dropout(layer.activation(layer.linear1(x_encoded))))
                x_encoded = layer.norm2(x_encoded + layer.dropout2(ff_output))
        else:
            x_encoded = self.transformer_encoder(x)
        
        x_pooled = self.pooling(x_encoded.transpose(1, 2)).squeeze(-1)
        
        features = self.fc(x_pooled)
        
        if return_features:
            if return_attention:
                return features, attention_weights
            return features
        
        emotion = self.emotion_classifier(features)
        
        if return_attention:
            return emotion, features, attention_weights
        return emotion, features
    
    def extract_features(self, x):
        with torch.no_grad():
            batch_size, seq_len, feature_dim = x.size()
            
            x = self.input_projection(x) * math.sqrt(self.d_model)
            x = self.pos_encoder(x)
            x_encoded = self.transformer_encoder(x)
            x_pooled = self.pooling(x_encoded.transpose(1, 2)).squeeze(-1)
            features = self.fc(x_pooled)
        return features
