import torch
import torch.nn as nn
import torch.nn.functional as F
import math


class PositionalEncoding(nn.Module):
    def __init__(self, hidden_dim, max_len=5000, dropout=0.1):
        super(PositionalEncoding, self).__init__()
        self.dropout = nn.Dropout(p=dropout)
        
        pe = torch.zeros(max_len, hidden_dim)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, hidden_dim, 2).float() * (-math.log(10000.0) / hidden_dim))
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        pe = pe.unsqueeze(0).transpose(0, 1)
        self.register_buffer('pe', pe)
    
    def forward(self, x):
        if x.dim() == 3:
            x = x + self.pe[:x.size(1), :].transpose(0, 1).unsqueeze(0)
        elif x.dim() == 2:
            x = x + self.pe[0, :].unsqueeze(0)
        return self.dropout(x)


class MultiHeadSelfAttention(nn.Module):
    def __init__(self, hidden_dim, num_heads=8, dropout=0.1):
        super(MultiHeadSelfAttention, self).__init__()
        assert hidden_dim % num_heads == 0
        
        self.hidden_dim = hidden_dim
        self.num_heads = num_heads
        self.head_dim = hidden_dim // num_heads
        
        self.query_proj = nn.Linear(hidden_dim, hidden_dim)
        self.key_proj = nn.Linear(hidden_dim, hidden_dim)
        self.value_proj = nn.Linear(hidden_dim, hidden_dim)
        
        self.out_proj = nn.Linear(hidden_dim, hidden_dim)
        self.dropout = nn.Dropout(dropout)
        self.scale = math.sqrt(self.head_dim)
    
    def forward(self, x, mask=None):
        batch_size = x.size(0)
        seq_len = x.size(1) if x.dim() == 3 else 1
        
        if x.dim() == 2:
            x = x.unsqueeze(1)
        
        Q = self.query_proj(x).view(batch_size, seq_len, self.num_heads, self.head_dim).transpose(1, 2)
        K = self.key_proj(x).view(batch_size, seq_len, self.num_heads, self.head_dim).transpose(1, 2)
        V = self.value_proj(x).view(batch_size, seq_len, self.num_heads, self.head_dim).transpose(1, 2)
        
        attention_scores = torch.matmul(Q, K.transpose(-2, -1)) / self.scale
        
        if mask is not None:
            attention_scores = attention_scores.masked_fill(mask == 0, -1e9)
        
        attention_weights = F.softmax(attention_scores, dim=-1)
        attention_weights = self.dropout(attention_weights)
        
        out = torch.matmul(attention_weights, V)
        out = out.transpose(1, 2).contiguous().view(batch_size, seq_len, self.hidden_dim)
        out = self.out_proj(out)
        
        if seq_len == 1:
            out = out.squeeze(1)
        
        return out, attention_weights


class CrossModalAttention(nn.Module):
    def __init__(self, visual_dim=512, audio_dim=512, hidden_dim=256, num_heads=8, dropout=0.1):
        super(CrossModalAttention, self).__init__()
        
        self.hidden_dim = hidden_dim
        self.num_heads = num_heads
        self.head_dim = hidden_dim // num_heads
        
        self.visual_proj = nn.Linear(visual_dim, hidden_dim)
        self.audio_proj = nn.Linear(audio_dim, hidden_dim)
        
        self.visual_norm = nn.LayerNorm(hidden_dim)
        self.audio_norm = nn.LayerNorm(hidden_dim)
        
        self.visual_query = nn.Linear(hidden_dim, hidden_dim)
        self.visual_key = nn.Linear(hidden_dim, hidden_dim)
        self.visual_value = nn.Linear(hidden_dim, hidden_dim)
        
        self.audio_query = nn.Linear(hidden_dim, hidden_dim)
        self.audio_key = nn.Linear(hidden_dim, hidden_dim)
        self.audio_value = nn.Linear(hidden_dim, hidden_dim)
        
        self.scale = math.sqrt(self.head_dim)
        self.dropout = nn.Dropout(dropout)
        
        self.visual_out = nn.Linear(hidden_dim, hidden_dim)
        self.audio_out = nn.Linear(hidden_dim, hidden_dim)
        
        self.final_visual_norm = nn.LayerNorm(hidden_dim)
        self.final_audio_norm = nn.LayerNorm(hidden_dim)
        
        self.modal_gate_visual = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.Sigmoid()
        )
        self.modal_gate_audio = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.Sigmoid()
        )
        
        self.positional_encoding = PositionalEncoding(hidden_dim, dropout=dropout)
    
    def cross_attention(self, query, key, value, query_proj, key_proj, value_proj):
        batch_size = query.size(0)
        seq_len_q = query.size(1) if query.dim() == 3 else 1
        seq_len_k = key.size(1) if key.dim() == 3 else 1
        
        if query.dim() == 2:
            query = query.unsqueeze(1)
        if key.dim() == 2:
            key = key.unsqueeze(1)
        if value.dim() == 2:
            value = value.unsqueeze(1)
        
        Q = query_proj(query).view(batch_size, seq_len_q, self.num_heads, self.head_dim).transpose(1, 2)
        K = key_proj(key).view(batch_size, seq_len_k, self.num_heads, self.head_dim).transpose(1, 2)
        V = value_proj(value).view(batch_size, seq_len_k, self.num_heads, self.head_dim).transpose(1, 2)
        
        attention_scores = torch.matmul(Q, K.transpose(-2, -1)) / self.scale
        attention_weights = F.softmax(attention_scores, dim=-1)
        attention_weights = self.dropout(attention_weights)
        
        out = torch.matmul(attention_weights, V)
        out = out.transpose(1, 2).contiguous().view(batch_size, seq_len_q, self.hidden_dim)
        
        if seq_len_q == 1:
            out = out.squeeze(1)
        
        return out, attention_weights
    
    def forward(self, visual_features, audio_features, return_attention=True):
        batch_size = visual_features.size(0)
        
        visual_proj = self.visual_proj(visual_features)
        audio_proj = self.audio_proj(audio_features)
        
        if visual_proj.dim() == 2:
            visual_proj = visual_proj.unsqueeze(1)
        if audio_proj.dim() == 2:
            audio_proj = audio_proj.unsqueeze(1)
        
        visual_proj = self.positional_encoding(visual_proj)
        audio_proj = self.positional_encoding(audio_proj)
        
        visual_proj = self.visual_norm(visual_proj)
        audio_proj = self.audio_norm(audio_proj)
        
        visual_self_attended, _ = self.cross_attention(
            visual_proj, visual_proj, visual_proj,
            self.visual_query, self.visual_key, self.visual_value
        )
        audio_self_attended, _ = self.cross_attention(
            audio_proj, audio_proj, audio_proj,
            self.audio_query, self.audio_key, self.audio_value
        )
        
        visual_proj_residual = visual_proj.squeeze(1) if visual_proj.dim() == 3 else visual_proj
        audio_proj_residual = audio_proj.squeeze(1) if audio_proj.dim() == 3 else audio_proj
        
        visual_self_attended = visual_self_attended + visual_proj_residual
        audio_self_attended = audio_self_attended + audio_proj_residual
        
        visual_cross_attended, visual_attention_weights = self.cross_attention(
            visual_self_attended, audio_self_attended, audio_self_attended,
            self.visual_query, self.audio_key, self.audio_value
        )
        audio_cross_attended, audio_attention_weights = self.cross_attention(
            audio_self_attended, visual_self_attended, visual_self_attended,
            self.audio_query, self.visual_key, self.visual_value
        )
        
        visual_cross_attended = self.visual_out(visual_cross_attended)
        audio_cross_attended = self.audio_out(audio_cross_attended)
        
        visual_attended = visual_self_attended + visual_cross_attended
        audio_attended = audio_self_attended + audio_cross_attended
        
        visual_attended = self.final_visual_norm(visual_attended)
        audio_attended = self.final_audio_norm(audio_attended)
        
        visual_concat = torch.cat([visual_attended, audio_attended], dim=-1)
        audio_concat = torch.cat([audio_attended, visual_attended], dim=-1)
        
        visual_gate = self.modal_gate_visual(visual_concat)
        audio_gate = self.modal_gate_audio(audio_concat)
        
        visual_final = visual_attended * visual_gate + audio_attended * (1 - visual_gate)
        audio_final = audio_attended * audio_gate + visual_attended * (1 - audio_gate)
        
        result = {
            'visual_attended': visual_final,
            'audio_attended': audio_final,
            'visual_self_attended': visual_self_attended,
            'audio_self_attended': audio_self_attended,
            'visual_cross_attended': visual_cross_attended,
            'audio_cross_attended': audio_cross_attended,
            'visual_gate': visual_gate,
            'audio_gate': audio_gate
        }
        
        if return_attention:
            result['visual_attention_weights'] = visual_attention_weights
            result['audio_attention_weights'] = audio_attention_weights
        
        return result


class CoAttention(nn.Module):
    def __init__(self, visual_dim=512, audio_dim=512, hidden_dim=256, dropout=0.1):
        super(CoAttention, self).__init__()
        
        self.hidden_dim = hidden_dim
        
        self.visual_proj = nn.Linear(visual_dim, hidden_dim)
        self.audio_proj = nn.Linear(audio_dim, hidden_dim)
        
        self.affinity_matrix = nn.Bilinear(hidden_dim, hidden_dim, 1, bias=False)
        
        self.visual_attention = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.Tanh(),
            nn.Linear(hidden_dim // 2, 1)
        )
        self.audio_attention = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.Tanh(),
            nn.Linear(hidden_dim // 2, 1)
        )
        
        self.fusion_layer = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim * 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim * 2, hidden_dim)
        )
        
        self.norm = nn.LayerNorm(hidden_dim)
    
    def forward(self, visual_features, audio_features):
        batch_size = visual_features.size(0)
        
        if visual_features.dim() == 2:
            visual_features = visual_features.unsqueeze(1)
        if audio_features.dim() == 2:
            audio_features = audio_features.unsqueeze(1)
        
        visual_proj = self.visual_proj(visual_features)
        audio_proj = self.audio_proj(audio_features)
        
        seq_len_v = visual_proj.size(1)
        seq_len_a = audio_proj.size(1)
        
        affinity = torch.zeros(batch_size, seq_len_v, seq_len_a).to(visual_features.device)
        for i in range(seq_len_v):
            for j in range(seq_len_a):
                affinity[:, i, j] = self.affinity_matrix(visual_proj[:, i, :], audio_proj[:, j, :]).squeeze(-1)
        
        visual_attn_map = F.softmax(affinity.mean(dim=2), dim=-1)
        audio_attn_map = F.softmax(affinity.mean(dim=1), dim=-1)
        
        visual_co_attended = torch.bmm(visual_attn_map.unsqueeze(1), visual_proj).squeeze(1)
        audio_co_attended = torch.bmm(audio_attn_map.unsqueeze(1), audio_proj).squeeze(1)
        
        visual_self_weights = F.softmax(self.visual_attention(visual_proj).squeeze(-1), dim=-1)
        audio_self_weights = F.softmax(self.audio_attention(audio_proj).squeeze(-1), dim=-1)
        
        visual_self_attended = torch.bmm(visual_self_weights.unsqueeze(1), visual_proj).squeeze(1)
        audio_self_attended = torch.bmm(audio_self_weights.unsqueeze(1), audio_proj).squeeze(1)
        
        visual_combined = visual_self_attended + visual_co_attended
        audio_combined = audio_self_attended + audio_co_attended
        
        concatenated = torch.cat([visual_combined, audio_combined], dim=-1)
        fused = self.fusion_layer(concatenated)
        fused = self.norm(fused)
        
        return {
            'fused_features': fused,
            'visual_co_attended': visual_co_attended,
            'audio_co_attended': audio_co_attended,
            'visual_self_attended': visual_self_attended,
            'audio_self_attended': audio_self_attended,
            'visual_attention_map': visual_attn_map,
            'audio_attention_map': audio_attn_map
        }


class GatedMultiModalAttention(nn.Module):
    def __init__(self, visual_dim=512, audio_dim=512, hidden_dim=512, num_heads=8, dropout=0.1):
        super(GatedMultiModalAttention, self).__init__()
        
        self.hidden_dim = hidden_dim
        
        self.cross_attention = CrossModalAttention(
            visual_dim=visual_dim,
            audio_dim=audio_dim,
            hidden_dim=hidden_dim // 2,
            num_heads=num_heads,
            dropout=dropout
        )
        
        self.co_attention = CoAttention(
            visual_dim=visual_dim,
            audio_dim=audio_dim,
            hidden_dim=hidden_dim // 2,
            dropout=dropout
        )
        
        self.modal_weight_predictor = nn.Sequential(
            nn.Linear(visual_dim + audio_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, 3),
            nn.Softmax(dim=-1)
        )
        
        self.fusion_gate = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.Sigmoid()
        )
        
        self.output_layer = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout)
        )
        
        self.norm = nn.LayerNorm(hidden_dim)
    
    def forward(self, visual_features, audio_features, return_weights=True):
        batch_size = visual_features.size(0)
        
        cross_output = self.cross_attention(visual_features, audio_features)
        co_output = self.co_attention(visual_features, audio_features)
        
        visual_combined = cross_output['visual_attended']
        audio_combined = cross_output['audio_attended']
        
        concat_for_weights = torch.cat([
            visual_features.view(batch_size, -1).mean(dim=0, keepdim=True).repeat(batch_size, 1)
            if visual_features.dim() > 2 else visual_features,
            audio_features.view(batch_size, -1).mean(dim=0, keepdim=True).repeat(batch_size, 1)
            if audio_features.dim() > 2 else audio_features
        ], dim=-1)
        
        modal_weights = self.modal_weight_predictor(concat_for_weights)
        
        co_fused = co_output['fused_features']
        cross_visual = visual_combined
        cross_audio = audio_combined
        
        if cross_visual.dim() == 3:
            cross_visual = cross_visual.mean(dim=1)
        if cross_audio.dim() == 3:
            cross_audio = cross_audio.mean(dim=1)
        
        cross_concat = torch.cat([cross_visual, cross_audio], dim=-1)
        
        if cross_concat.size(-1) != co_fused.size(-1):
            target_dim = co_fused.size(-1)
            if cross_concat.size(-1) < target_dim:
                padding = torch.zeros(batch_size, target_dim - cross_concat.size(-1)).to(cross_concat.device)
                cross_concat = torch.cat([cross_concat, padding], dim=-1)
            else:
                cross_concat = cross_concat[:, :target_dim]
        
        weighted_fusion = (
            modal_weights[:, 0:1] * co_fused +
            modal_weights[:, 1:2] * cross_concat +
            modal_weights[:, 2:3] * (co_fused + cross_concat) / 2
        )
        
        gate_input = torch.cat([co_fused, cross_concat], dim=-1)
        fusion_gate = self.fusion_gate(gate_input)
        
        gated_output = fusion_gate * co_fused + (1 - fusion_gate) * cross_concat
        
        combined = weighted_fusion + gated_output
        output = self.output_layer(combined)
        output = self.norm(output)
        
        result = {
            'fused_features': output,
            'co_fused': co_fused,
            'cross_fused': cross_concat,
            'modal_weights': modal_weights,
            'fusion_gate': fusion_gate,
            'visual_attended': visual_combined,
            'audio_attended': audio_combined
        }
        
        if return_weights:
            result['visual_attention_weights'] = cross_output.get('visual_attention_weights')
            result['audio_attention_weights'] = cross_output.get('audio_attention_weights')
            result['co_visual_attention'] = co_output.get('visual_attention_map')
            result['co_audio_attention'] = co_output.get('audio_attention_map')
        
        return result


class FeatureFusion(nn.Module):
    def __init__(self, visual_dim=512, audio_dim=512, hidden_dim=512, 
                 num_classes=8, dropout=0.5, use_advanced_attention=True):
        super(FeatureFusion, self).__init__()
        
        self.use_advanced_attention = use_advanced_attention
        self.hidden_dim = hidden_dim
        
        if use_advanced_attention:
            self.gated_attention = GatedMultiModalAttention(
                visual_dim=visual_dim,
                audio_dim=audio_dim,
                hidden_dim=hidden_dim,
                num_heads=8,
                dropout=dropout
            )
            
            self.fusion_input_dim = hidden_dim
        else:
            self.cross_attention = CrossModalAttention(
                visual_dim=visual_dim,
                audio_dim=audio_dim,
                hidden_dim=256,
                num_heads=8
            )
            self.fusion_input_dim = visual_dim + audio_dim
        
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
        
        self.gated_fusion = nn.Sequential(
            nn.Linear(visual_dim + audio_dim, hidden_dim * 2),
            nn.Sigmoid()
        )
        self.gated_transform = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.ReLU()
        )
        
        self.classifier_input_dim = hidden_dim * 2 if use_advanced_attention else hidden_dim
        
        self.classifier = nn.Sequential(
            nn.Linear(self.classifier_input_dim, hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.BatchNorm1d(hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, num_classes)
        )
        
        self.emotion_labels = ['开心', '悲伤', '愤怒', '恐惧', '惊讶', '厌恶', '中性', '假笑', '压抑']
        
        self._initialize_weights()
    
    def _initialize_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_normal_(m.weight)
                if m.bias is not None:
                    nn.init.constant_(m.bias, 0)
            elif isinstance(m, (nn.BatchNorm1d, nn.LayerNorm)):
                nn.init.constant_(m.weight, 1)
                nn.init.constant_(m.bias, 0)
    
    def forward(self, visual_features, audio_features, return_attention=False):
        batch_size = visual_features.size(0)
        
        if self.use_advanced_attention:
            attention_output = self.gated_attention(visual_features, audio_features, return_weights=return_attention)
            fused_features = attention_output['fused_features']
        else:
            attention_output = self.cross_attention(visual_features, audio_features)
            fused_features = attention_output['visual_attended']
        
        concat_features = torch.cat([
            visual_features.view(batch_size, -1) if visual_features.dim() > 2 else visual_features,
            audio_features.view(batch_size, -1) if audio_features.dim() > 2 else audio_features
        ], dim=-1)
        
        concat_fused = self.concat_fusion(concat_features)
        
        if self.use_advanced_attention:
            final_features = torch.cat([fused_features, concat_fused], dim=-1)
        else:
            final_features = concat_fused
        
        emotions = self.classifier(final_features)
        
        output = {
            'emotions': emotions,
            'fusion_features': final_features,
            'concat_fused': concat_fused,
            'visual_features': visual_features,
            'audio_features': audio_features
        }
        
        if self.use_advanced_attention:
            output['attention_fused'] = fused_features
            output['modal_weights'] = attention_output.get('modal_weights')
            output['fusion_gate'] = attention_output.get('fusion_gate')
        
        if return_attention:
            if self.use_advanced_attention:
                output['visual_attention_weights'] = attention_output.get('visual_attention_weights')
                output['audio_attention_weights'] = attention_output.get('audio_attention_weights')
                output['co_visual_attention'] = attention_output.get('co_visual_attention')
                output['co_audio_attention'] = attention_output.get('co_audio_attention')
            else:
                output['visual_attention_weights'] = attention_output.get('visual_attention_weights')
                output['audio_attention_weights'] = attention_output.get('audio_attention_weights')
        
        return output
    
    def predict(self, visual_features, audio_features):
        with torch.no_grad():
            output = self.forward(visual_features, audio_features, return_attention=True)
            emotions = output['emotions']
            predictions = torch.argmax(emotions, dim=-1)
            probabilities = F.softmax(emotions, dim=-1)
            
            emotion_labels = []
            emotion_probs = []
            for i in range(len(predictions)):
                pred_idx = predictions[i].item()
                if pred_idx < len(self.emotion_labels):
                    emotion_labels.append(self.emotion_labels[pred_idx])
                else:
                    emotion_labels.append('未知')
                emotion_probs.append(probabilities[i].cpu().numpy().tolist())
            
            return {
                'predictions': predictions,
                'probabilities': probabilities,
                'emotion_labels': emotion_labels,
                'emotion_probabilities': emotion_probs,
                **output
            }
    
    def get_attention_visualization(self, visual_features, audio_features):
        with torch.no_grad():
            output = self.forward(visual_features, audio_features, return_attention=True)
            
            vis_data = {
                'modal_weights': None,
                'fusion_gate': None,
                'visual_attention': None,
                'audio_attention': None
            }
            
            if output.get('modal_weights') is not None:
                vis_data['modal_weights'] = output['modal_weights'][0].cpu().numpy().tolist()
            
            if output.get('fusion_gate') is not None:
                vis_data['fusion_gate'] = output['fusion_gate'][0].cpu().numpy().tolist()
            
            if output.get('visual_attention_weights') is not None:
                attn = output['visual_attention_weights'][0]
                if attn.dim() == 3:
                    attn = attn.mean(dim=0)
                vis_data['visual_attention'] = attn.cpu().numpy().tolist()
            
            if output.get('audio_attention_weights') is not None:
                attn = output['audio_attention_weights'][0]
                if attn.dim() == 3:
                    attn = attn.mean(dim=0)
                vis_data['audio_attention'] = attn.cpu().numpy().tolist()
            
            return vis_data
