import torch
import torch.nn as nn
import torch.nn.functional as F

class LSTMModel(nn.Module):
    def __init__(self, input_size=128, hidden_size=256, num_layers=2, 
                 num_classes=8, feature_dim=512, dropout=0.5):
        super(LSTMModel, self).__init__()
        
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        
        self.conv1 = nn.Conv1d(input_size, 64, kernel_size=3, padding=1)
        self.bn1 = nn.BatchNorm1d(64)
        self.conv2 = nn.Conv1d(64, 128, kernel_size=3, padding=1)
        self.bn2 = nn.BatchNorm1d(128)
        
        self.lstm = nn.LSTM(
            input_size=128,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            bidirectional=True,
            dropout=dropout if num_layers > 1 else 0
        )
        
        self.attention = nn.Sequential(
            nn.Linear(hidden_size * 2, hidden_size),
            nn.Tanh(),
            nn.Linear(hidden_size, 1)
        )
        
        self.fc = nn.Sequential(
            nn.Linear(hidden_size * 2, 512),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(512, feature_dim),
            nn.ReLU()
        )
        
        self.emotion_classifier = nn.Linear(feature_dim, num_classes)
        
    def attention_net(self, lstm_output):
        attention_weights = self.attention(lstm_output)
        attention_weights = F.softmax(attention_weights, dim=1)
        
        output = torch.sum(attention_weights * lstm_output, dim=1)
        return output, attention_weights
    
    def forward(self, x, return_features=False):
        batch_size, seq_len, feature_dim = x.size()
        
        x = x.permute(0, 2, 1)
        x = F.relu(self.bn1(self.conv1(x)))
        x = F.relu(self.bn2(self.conv2(x)))
        x = x.permute(0, 2, 1)
        
        h0 = torch.zeros(self.num_layers * 2, x.size(0), self.hidden_size).to(x.device)
        c0 = torch.zeros(self.num_layers * 2, x.size(0), self.hidden_size).to(x.device)
        
        lstm_out, _ = self.lstm(x, (h0, c0))
        
        attn_out, attn_weights = self.attention_net(lstm_out)
        
        features = self.fc(attn_out)
        
        if return_features:
            return features, attn_weights
        
        emotion = self.emotion_classifier(features)
        return emotion, features, attn_weights
    
    def extract_features(self, x):
        with torch.no_grad():
            batch_size, seq_len, feature_dim = x.size()
            
            x = x.permute(0, 2, 1)
            x = F.relu(self.bn1(self.conv1(x)))
            x = F.relu(self.bn2(self.conv2(x)))
            x = x.permute(0, 2, 1)
            
            h0 = torch.zeros(self.num_layers * 2, x.size(0), self.hidden_size).to(x.device)
            c0 = torch.zeros(self.num_layers * 2, x.size(0), self.hidden_size).to(x.device)
            
            lstm_out, _ = self.lstm(x, (h0, c0))
            
            attn_out, attn_weights = self.attention_net(lstm_out)
            
            features = self.fc(attn_out)
        return features
