import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from collections import deque
import math


class FacialLandmarkAnalyzer:
    def __init__(self):
        self.eye_indices = list(range(36, 48))
        self.mouth_indices = list(range(48, 68))
        self.left_eye_indices = list(range(36, 42))
        self.right_eye_indices = list(range(42, 48))
        self.left_eyebrow_indices = list(range(17, 22))
        self.right_eyebrow_indices = list(range(22, 27))
        self.cheek_indices = list(range(1, 16))
        self.nose_indices = list(range(27, 36))
    
    def analyze_smile_features(self, landmarks):
        if landmarks is None or len(landmarks) == 0:
            return None
        
        landmarks = np.array(landmarks)
        if landmarks.ndim == 3:
            landmarks = landmarks[0]
        
        features = {}
        
        left_eye = landmarks[self.left_eye_indices]
        right_eye = landmarks[self.right_eye_indices]
        
        left_eye_height = np.max(left_eye[:, 1]) - np.min(left_eye[:, 1])
        right_eye_height = np.max(right_eye[:, 1]) - np.min(right_eye[:, 1])
        features['eye_closure_left'] = left_eye_height
        features['eye_closure_right'] = right_eye_height
        features['eye_closure_symmetry'] = 1 - abs(left_eye_height - right_eye_height) / max(left_eye_height, right_eye_height, 1)
        
        left_eyebrow = landmarks[self.left_eyebrow_indices]
        right_eyebrow = landmarks[self.right_eyebrow_indices]
        
        left_eyebrow_y = np.mean(left_eyebrow[:, 1])
        right_eyebrow_y = np.mean(right_eyebrow[:, 1])
        features['eyebrow_raise_left'] = left_eyebrow_y
        features['eyebrow_raise_right'] = right_eyebrow_y
        features['eyebrow_symmetry'] = 1 - abs(left_eyebrow_y - right_eyebrow_y) / max(abs(left_eyebrow_y), abs(right_eyebrow_y), 1)
        
        mouth = landmarks[self.mouth_indices]
        
        mouth_left = mouth[0]
        mouth_right = mouth[6]
        mouth_top = mouth[3]
        mouth_bottom = mouth[9]
        
        mouth_width = np.linalg.norm(mouth_right - mouth_left)
        mouth_height = np.linalg.norm(mouth_bottom - mouth_top)
        
        features['mouth_width'] = mouth_width
        features['mouth_height'] = mouth_height
        features['mouth_aspect_ratio'] = mouth_width / max(mouth_height, 1)
        
        upper_lip = mouth[13]
        lower_lip = mouth[19]
        lip_corner_left = mouth[6]
        lip_corner_right = mouth[0]
        
        lip_corner_avg_y = (lip_corner_left[1] + lip_corner_right[1]) / 2
        lip_center_y = (upper_lip[1] + lower_lip[1]) / 2
        
        features['smile_curl'] = lip_center_y - lip_corner_avg_y
        
        cheek_left = landmarks[2]
        cheek_right = landmarks[14]
        nose_tip = landmarks[30]
        
        cheek_raise_left = nose_tip[1] - cheek_left[1]
        cheek_raise_right = nose_tip[1] - cheek_right[1]
        
        features['cheek_raise_left'] = cheek_raise_left
        features['cheek_raise_right'] = cheek_raise_right
        features['cheek_symmetry'] = 1 - abs(cheek_raise_left - cheek_raise_right) / max(abs(cheek_raise_left), abs(cheek_raise_right), 1)
        
        left_eye_center = np.mean(left_eye, axis=0)
        right_eye_center = np.mean(right_eye, axis=0)
        face_midline = (left_eye_center + right_eye_center) / 2
        
        left_symmetry_score = 0
        right_symmetry_score = 0
        
        for i in range(0, 8):
            left_point = landmarks[i]
            right_point = landmarks[16 - i]
            
            left_dist = np.linalg.norm(left_point[:2] - face_midline[:2])
            right_dist = np.linalg.norm(right_point[:2] - face_midline[:2])
            
            left_symmetry_score += left_dist
            right_symmetry_score += right_dist
        
        features['face_symmetry'] = 1 - abs(left_symmetry_score - right_symmetry_score) / max(left_symmetry_score, right_symmetry_score, 1)
        
        return features


class TemporalSmileAnalyzer:
    def __init__(self, window_size=30):
        self.window_size = window_size
        self.feature_history = deque(maxlen=window_size)
        self.timestamps = deque(maxlen=window_size)
    
    def add_features(self, features, timestamp=None):
        if features is not None:
            self.feature_history.append(features)
            if timestamp is None:
                timestamp = len(self.feature_history)
            self.timestamps.append(timestamp)
    
    def analyze_temporal_patterns(self):
        if len(self.feature_history) < 5:
            return None
        
        history = list(self.feature_history)
        
        temporal_features = {}
        
        mar_values = [f.get('mouth_aspect_ratio', 0) for f in history]
        curl_values = [f.get('smile_curl', 0) for f in history]
        eye_closure_values = [(f.get('eye_closure_left', 0) + f.get('eye_closure_right', 0)) / 2 for f in history]
        
        mar_array = np.array(mar_values)
        curl_array = np.array(curl_values)
        eye_array = np.array(eye_closure_values)
        
        mar_rate = np.gradient(mar_array)
        curl_rate = np.gradient(curl_array)
        eye_rate = np.gradient(eye_array)
        
        temporal_features['mar_onset_speed'] = np.max(mar_rate) if len(mar_rate) > 0 else 0
        temporal_features['mar_offset_speed'] = np.min(mar_rate) if len(mar_rate) > 0 else 0
        
        onset_idx = np.argmax(mar_rate) if len(mar_rate) > 0 else 0
        offset_idx = np.argmin(mar_rate) if len(mar_rate) > 0 else 0
        
        if onset_idx < offset_idx and len(self.timestamps) > offset_idx:
            duration = self.timestamps[offset_idx] - self.timestamps[onset_idx]
        else:
            duration = len(self.feature_history)
        
        temporal_features['smile_duration'] = duration
        
        temporal_features['mar_variance'] = np.var(mar_array)
        temporal_features['curl_variance'] = np.var(curl_array)
        temporal_features['eye_variance'] = np.var(eye_array)
        
        if len(mar_values) > 10:
            first_half = mar_values[:len(mar_values)//2]
            second_half = mar_values[len(mar_values)//2:]
            
            temporal_features['mar_decay'] = np.mean(first_half) - np.mean(second_half)
        
        mar_eye_corr = np.corrcoef(mar_array, eye_array)[0, 1] if len(mar_array) > 1 else 0
        mar_curl_corr = np.corrcoef(mar_array, curl_array)[0, 1] if len(mar_array) > 1 else 0
        
        temporal_features['mar_eye_correlation'] = mar_eye_corr if not np.isnan(mar_eye_corr) else 0
        temporal_features['mar_curl_correlation'] = mar_curl_corr if not np.isnan(mar_curl_corr) else 0
        
        symmetry_values = [f.get('face_symmetry', 0.5) for f in history]
        temporal_features['symmetry_stability'] = 1 - np.var(symmetry_values)
        
        return temporal_features
    
    def reset(self):
        self.feature_history.clear()
        self.timestamps.clear()


class VoiceTensionAnalyzer:
    def __init__(self):
        pass
    
    def analyze_tension_features(self, audio_features=None, pitch_values=None, energy_values=None):
        tension_features = {}
        
        if pitch_values is not None and len(pitch_values) > 0:
            pitch_array = np.array(pitch_values)
            
            mean_pitch = np.mean(pitch_array)
            std_pitch = np.std(pitch_array)
            
            tension_features['pitch_mean'] = mean_pitch
            tension_features['pitch_std'] = std_pitch
            tension_features['pitch_variability'] = std_pitch / max(mean_pitch, 1)
            
            pitch_gradient = np.gradient(pitch_array)
            tension_features['pitch_gradient_mean'] = np.mean(np.abs(pitch_gradient))
            tension_features['pitch_gradient_max'] = np.max(np.abs(pitch_gradient))
        
        if energy_values is not None and len(energy_values) > 0:
            energy_array = np.array(energy_values)
            
            mean_energy = np.mean(energy_array)
            std_energy = np.std(energy_array)
            
            tension_features['energy_mean'] = mean_energy
            tension_features['energy_std'] = std_energy
            tension_features['energy_variability'] = std_energy / max(mean_energy, 1)
            
            energy_gradient = np.gradient(energy_array)
            tension_features['energy_gradient_mean'] = np.mean(np.abs(energy_gradient))
        
        if audio_features is not None:
            if isinstance(audio_features, torch.Tensor):
                audio_features = audio_features.detach().cpu().numpy()
            
            if audio_features.ndim > 1:
                audio_features = audio_features.flatten()
            
            tension_features['feature_mean'] = float(np.mean(audio_features))
            tension_features['feature_std'] = float(np.std(audio_features))
            tension_features['feature_max'] = float(np.max(audio_features))
            tension_features['feature_min'] = float(np.min(audio_features))
        
        return tension_features
    
    def calculate_tension_score(self, tension_features):
        score = 0.5
        weights = 0
        
        if 'pitch_variability' in tension_features:
            pv = tension_features['pitch_variability']
            if pv < 0.1:
                score += 0.2
            elif pv > 0.3:
                score -= 0.1
            weights += 1
        
        if 'pitch_gradient_mean' in tension_features:
            pg = tension_features['pitch_gradient_mean']
            if pg > 50:
                score += 0.15
            weights += 1
        
        if 'energy_variability' in tension_features:
            ev = tension_features['energy_variability']
            if ev < 0.1:
                score += 0.15
            weights += 1
        
        if 'feature_std' in tension_features:
            fs = tension_features['feature_std']
            if fs < 0.1:
                score += 0.1
            weights += 1
        
        if weights > 0:
            score = max(0, min(1, score))
        
        return score


class MicroexpressionDetector:
    def __init__(self, threshold=0.3):
        self.threshold = threshold
        self.feature_history = deque(maxlen=60)
    
    def add_frame_features(self, features):
        if features is not None:
            self.feature_history.append(features)
    
    def detect_microexpressions(self):
        if len(self.feature_history) < 10:
            return None
        
        history = list(self.feature_history)
        
        micro_features = {
            'has_microexpression': False,
            'microexpression_type': None,
            'confidence': 0.0,
            'duration_frames': 0,
            'intensity': 0.0
        }
        
        mar_values = [f.get('mouth_aspect_ratio', 0) for f in history]
        eye_closure_values = [(f.get('eye_closure_left', 0) + f.get('eye_closure_right', 0)) / 2 for f in history]
        eyebrow_values = [(f.get('eyebrow_raise_left', 0) + f.get('eyebrow_raise_right', 0)) / 2 for f in history]
        
        mar_changes = np.abs(np.gradient(mar_values))
        eye_changes = np.abs(np.gradient(eye_closure_values))
        brow_changes = np.abs(np.gradient(eyebrow_values))
        
        mar_threshold = np.mean(mar_changes) + 2 * np.std(mar_changes)
        eye_threshold = np.mean(eye_changes) + 2 * np.std(eye_changes)
        brow_threshold = np.mean(brow_changes) + 2 * np.std(brow_changes)
        
        rapid_mar = mar_changes > mar_threshold
        rapid_eye = eye_changes > eye_threshold
        rapid_brow = brow_changes > brow_threshold
        
        rapid_changes = rapid_mar | rapid_eye | rapid_brow
        
        if np.any(rapid_changes):
            change_indices = np.where(rapid_changes)[0]
            
            for idx in change_indices:
                start_idx = max(0, idx - 2)
                end_idx = min(len(history), idx + 8)
                
                duration = end_idx - start_idx
                
                if 3 <= duration <= 16:
                    micro_features['has_microexpression'] = True
                    micro_features['duration_frames'] = duration
                    
                    mar_intensity = np.max(mar_changes[start_idx:end_idx]) / mar_threshold if mar_threshold > 0 else 0
                    eye_intensity = np.max(eye_changes[start_idx:end_idx]) / eye_threshold if eye_threshold > 0 else 0
                    brow_intensity = np.max(brow_changes[start_idx:end_idx]) / brow_threshold if brow_threshold > 0 else 0
                    
                    micro_features['intensity'] = float(np.mean([mar_intensity, eye_intensity, brow_intensity]))
                    micro_features['confidence'] = min(1.0, micro_features['intensity'] * 0.5)
                    
                    if mar_intensity > eye_intensity and mar_intensity > brow_intensity:
                        micro_features['microexpression_type'] = 'mouth'
                    elif eye_intensity > brow_intensity:
                        micro_features['microexpression_type'] = 'eye'
                    else:
                        micro_features['microexpression_type'] = 'eyebrow'
                    
                    break
        
        return micro_features
    
    def reset(self):
        self.feature_history.clear()


class EmotionConflictAnalyzer:
    def __init__(self):
        self.emotion_categories = {
            'positive': ['开心', '惊喜'],
            'negative': ['悲伤', '愤怒', '恐惧', '厌恶'],
            'neutral': ['中性']
        }
    
    def analyze_conflict(self, visual_emotions, audio_emotions, visual_confidence=None, audio_confidence=None):
        conflict_features = {
            'is_conflicting': False,
            'conflict_score': 0.0,
            'conflict_type': None,
            'visual_emotion': None,
            'audio_emotion': None
        }
        
        if visual_emotions is None or audio_emotions is None:
            return conflict_features
        
        if isinstance(visual_emotions, torch.Tensor):
            visual_emotions = visual_emotions.detach().cpu().numpy()
        if isinstance(audio_emotions, torch.Tensor):
            audio_emotions = audio_emotions.detach().cpu().numpy()
        
        if visual_emotions.ndim > 1:
            visual_pred = np.argmax(visual_emotions, axis=-1)
        else:
            visual_pred = visual_emotions
        
        if audio_emotions.ndim > 1:
            audio_pred = np.argmax(audio_emotions, axis=-1)
        else:
            audio_pred = audio_emotions
        
        emotion_labels = ['开心', '悲伤', '愤怒', '恐惧', '惊讶', '厌恶', '中性', '假笑', '压抑']
        
        visual_emotion_label = emotion_labels[visual_pred[0]] if isinstance(visual_pred, np.ndarray) and len(visual_pred) > 0 else emotion_labels[int(visual_pred)]
        audio_emotion_label = emotion_labels[audio_pred[0]] if isinstance(audio_pred, np.ndarray) and len(audio_pred) > 0 else emotion_labels[int(audio_pred)]
        
        conflict_features['visual_emotion'] = visual_emotion_label
        conflict_features['audio_emotion'] = audio_emotion_label
        
        def get_valence(label):
            if label in self.emotion_categories['positive']:
                return 1
            elif label in self.emotion_categories['negative']:
                return -1
            else:
                return 0
        
        visual_valence = get_valence(visual_emotion_label)
        audio_valence = get_valence(audio_emotion_label)
        
        if visual_valence != audio_valence and visual_valence != 0 and audio_valence != 0:
            conflict_features['is_conflicting'] = True
            conflict_features['conflict_type'] = 'valence'
            conflict_features['conflict_score'] = 0.8
        
        elif visual_emotion_label != audio_emotion_label:
            if visual_valence == audio_valence and visual_valence != 0:
                conflict_features['conflict_type'] = 'same_valence_different_emotion'
                conflict_features['conflict_score'] = 0.4
            else:
                conflict_features['conflict_type'] = 'different_emotion'
                conflict_features['conflict_score'] = 0.3
        
        if visual_confidence is not None and audio_confidence is not None:
            if isinstance(visual_confidence, torch.Tensor):
                visual_conf = visual_confidence.detach().cpu().numpy()
            else:
                visual_conf = np.array(visual_confidence)
            
            if isinstance(audio_confidence, torch.Tensor):
                audio_conf = audio_confidence.detach().cpu().numpy()
            else:
                audio_conf = np.array(audio_confidence)
            
            confidence_diff = np.abs(np.max(visual_conf) - np.max(audio_conf))
            conflict_features['confidence_difference'] = float(confidence_diff)
            
            if confidence_diff > 0.5 and conflict_features['is_conflicting']:
                conflict_features['conflict_score'] = min(1.0, conflict_features['conflict_score'] + 0.15)
        
        return conflict_features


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
        
        self.duchenne_classifier = nn.Sequential(
            nn.Linear((hidden_dim // 2) + (hidden_dim // 2) + (hidden_dim // 4), hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.BatchNorm1d(hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, 2)
        )
        
        self.facial_analyzer = FacialLandmarkAnalyzer()
        self.temporal_analyzer = TemporalSmileAnalyzer(window_size=30)
        
        self.duchenne_threshold = 0.5
        self.symmetry_threshold = 0.7
        self.duration_threshold_min = 0.5
        self.duration_threshold_max = 4.0
        
        self.emotion_labels = ['真笑', '假笑']
    
    def forward(self, visual_features, audio_features=None, temporal_features=None, facial_landmarks=None):
        batch_size = visual_features.size(0)
        
        if visual_features.dim() > 2:
            visual_features = visual_features.view(batch_size, -1)
        
        smile_features = self.smile_feature_extractor(visual_features)
        
        if temporal_features is not None:
            if temporal_features.dim() == 2:
                temporal_features = temporal_features.unsqueeze(0)
            lstm_out, _ = self.temporal_consistency(temporal_features)
            temporal_out = lstm_out[:, -1, :] if lstm_out.dim() == 3 else lstm_out
        else:
            temporal_out = torch.zeros(batch_size, 128).to(visual_features.device)
        
        muscle_activation = self.muscle_activation_analyzer(visual_features)
        
        combined = torch.cat([smile_features, temporal_out, muscle_activation], dim=-1)
        
        output = self.duchenne_classifier(combined)
        probabilities = F.softmax(output, dim=-1)
        
        facial_features = None
        if facial_landmarks is not None:
            facial_features = self.facial_analyzer.analyze_smile_features(facial_landmarks)
        
        return {
            'logits': output,
            'probabilities': probabilities,
            'smile_features': smile_features,
            'muscle_activation': muscle_activation,
            'temporal_features': temporal_out,
            'facial_features': facial_features
        }
    
    def detect(self, visual_features, threshold=0.5, facial_landmarks=None, temporal_features=None):
        with torch.no_grad():
            output = self.forward(visual_features, facial_landmarks=facial_landmarks, temporal_features=temporal_features)
            probabilities = output['probabilities']
            predictions = (probabilities[:, 1] > threshold).float()
            
            fake_smile_prob = probabilities[:, 1].cpu().numpy()
            genuine_smile_prob = probabilities[:, 0].cpu().numpy()
            
            facial_features = output.get('facial_features')
            
            results = []
            for i in range(len(predictions)):
                result = {
                    'is_fake_smile': bool(predictions[i].item() == 1),
                    'fake_smile_confidence': float(fake_smile_prob[i]),
                    'genuine_smile_confidence': float(genuine_smile_prob[i]),
                    'confidence': float(max(fake_smile_prob[i], genuine_smile_prob[i])),
                    'smile_type': '假笑' if predictions[i].item() == 1 else '真笑',
                    'analysis_details': {}
                }
                
                if facial_features is not None:
                    result['analysis_details'] = self._generate_fake_smile_analysis(facial_features, result['is_fake_smile'])
                
                results.append(result)
            
            return results, output
    
    def _generate_fake_smile_analysis(self, facial_features, is_fake):
        analysis = {
            'eye_involvement': {
                'score': 0.5,
                'description': '眼部肌肉活动检测中',
                'indicators': []
            },
            'symmetry': {
                'score': 0.5,
                'description': '面部对称性分析中',
                'indicators': []
            },
            'timing': {
                'score': 0.5,
                'description': '表情时序分析中',
                'indicators': []
            },
            'muscle_pattern': {
                'score': 0.5,
                'description': '肌肉活动模式分析中',
                'indicators': []
            }
        }
        
        eye_closure_symmetry = facial_features.get('eye_closure_symmetry', 0.5)
        cheek_symmetry = facial_features.get('cheek_symmetry', 0.5)
        
        avg_eye_symmetry = (eye_closure_symmetry + cheek_symmetry) / 2
        analysis['eye_involvement']['score'] = float(avg_eye_symmetry)
        
        if avg_eye_symmetry > 0.7:
            analysis['eye_involvement']['description'] = '眼周肌肉自然参与，符合杜乡微笑特征'
            analysis['eye_involvement']['indicators'].append('眼角出现皱纹（鱼尾纹）')
            analysis['eye_involvement']['indicators'].append('脸颊自然提升')
        else:
            analysis['eye_involvement']['description'] = '眼周肌肉参与不足，可能为非杜乡微笑'
            analysis['eye_involvement']['indicators'].append('眼部闭合不自然')
            analysis['eye_involvement']['indicators'].append('脸颊提升不对称')
        
        face_symmetry = facial_features.get('face_symmetry', 0.5)
        eyebrow_symmetry = facial_features.get('eyebrow_symmetry', 0.5)
        
        avg_symmetry = (face_symmetry + eyebrow_symmetry) / 2
        analysis['symmetry']['score'] = float(avg_symmetry)
        
        if avg_symmetry > 0.8:
            analysis['symmetry']['description'] = '面部高度对称'
            analysis['symmetry']['indicators'].append('左右脸表情一致')
        else:
            analysis['symmetry']['description'] = '面部对称性不足'
            analysis['symmetry']['indicators'].append('表情可能存在不对称')
        
        smile_curl = facial_features.get('smile_curl', 0)
        mouth_aspect_ratio = facial_features.get('mouth_aspect_ratio', 1)
        
        if smile_curl > 0:
            analysis['muscle_pattern']['score'] = 0.8
            analysis['muscle_pattern']['description'] = '嘴角自然上扬'
            analysis['muscle_pattern']['indicators'].append('微笑曲线自然')
        else:
            analysis['muscle_pattern']['score'] = 0.3
            analysis['muscle_pattern']['description'] = '嘴角上扬不明显'
            analysis['muscle_pattern']['indicators'].append('微笑可能较为僵硬')
        
        return analysis
    
    def add_temporal_features(self, facial_features, timestamp=None):
        self.temporal_analyzer.add_features(facial_features, timestamp)
    
    def get_temporal_analysis(self):
        return self.temporal_analyzer.analyze_temporal_patterns()
    
    def reset_temporal(self):
        self.temporal_analyzer.reset()


class SuppressedEmotionDetector(nn.Module):
    def __init__(self, feature_dim=512, hidden_dim=256, num_emotions=8, dropout=0.5):
        super(SuppressedEmotionDetector, self).__init__()
        
        self.emotion_conflict_analyzer_nn = nn.Sequential(
            nn.Linear(feature_dim * 2, hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.BatchNorm1d(hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout)
        )
        
        self.microexpression_detector_nn = nn.Sequential(
            nn.Linear(feature_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, hidden_dim // 4),
            nn.Sigmoid()
        )
        
        self.voice_tension_analyzer_nn = nn.Sequential(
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
        
        self.emotion_conflict_analyzer = EmotionConflictAnalyzer()
        self.voice_tension_analyzer = VoiceTensionAnalyzer()
        self.microexpression_detector = MicroexpressionDetector()
        
        self.suppression_threshold = 0.5
        self.conflict_threshold = 0.4
        self.tension_threshold = 0.6
        
        self.emotion_labels = ['开心', '悲伤', '愤怒', '恐惧', '惊讶', '厌恶', '中性', '压抑']
    
    def forward(self, visual_features, audio_features, emotion_probabilities=None, 
                pitch_values=None, energy_values=None, facial_landmarks=None):
        batch_size = visual_features.size(0)
        
        if visual_features.dim() > 2:
            visual_features = visual_features.view(batch_size, -1)
        if audio_features.dim() > 2:
            audio_features = audio_features.view(batch_size, -1)
        
        cross_modal = torch.cat([visual_features, audio_features], dim=-1)
        emotion_conflict = self.emotion_conflict_analyzer_nn(cross_modal)
        
        microexpression = self.microexpression_detector_nn(visual_features)
        
        voice_tension = self.voice_tension_analyzer_nn(audio_features)
        
        if emotion_probabilities is not None:
            if emotion_probabilities.dim() == 1:
                emotion_probabilities = emotion_probabilities.unsqueeze(0)
            context = self.context_analyzer(emotion_probabilities)
        else:
            context = torch.zeros(batch_size, 64).to(visual_features.device)
        
        combined = torch.cat([emotion_conflict, microexpression, voice_tension, context], dim=-1)
        
        suppression_output = self.classifier(combined)
        suppression_probabilities = F.softmax(suppression_output, dim=-1)
        
        suppressed_emotion = self.suppressed_emotion_classifier(combined)
        suppressed_emotion_prob = F.softmax(suppressed_emotion, dim=-1)
        
        additional_features = {}
        
        if pitch_values is not None or energy_values is not None:
            tension_features = self.voice_tension_analyzer.analyze_tension_features(
                pitch_values=pitch_values,
                energy_values=energy_values
            )
            additional_features['voice_tension_features'] = tension_features
            additional_features['voice_tension_score'] = self.voice_tension_analyzer.calculate_tension_score(tension_features)
        
        return {
            'suppression_logits': suppression_output,
            'suppression_probabilities': suppression_probabilities,
            'suppressed_emotion_logits': suppressed_emotion,
            'suppressed_emotion_probabilities': suppressed_emotion_prob,
            'emotion_conflict': emotion_conflict,
            'microexpression': microexpression,
            'voice_tension': voice_tension,
            'context': context,
            **additional_features
        }
    
    def detect(self, visual_features, audio_features, emotion_probabilities=None, 
               threshold=0.5, pitch_values=None, energy_values=None, 
               facial_landmarks=None, visual_emotions=None, audio_emotions=None):
        with torch.no_grad():
            output = self.forward(
                visual_features, audio_features, emotion_probabilities,
                pitch_values, energy_values, facial_landmarks
            )
            
            suppression_prob = output['suppression_probabilities']
            predictions = (suppression_prob[:, 1] > threshold).float()
            
            suppressed_emotion_prob = output['suppressed_emotion_probabilities']
            suppressed_emotion_pred = torch.argmax(suppressed_emotion_prob, dim=-1)
            
            conflict_analysis = None
            if visual_emotions is not None and audio_emotions is not None:
                conflict_analysis = self.emotion_conflict_analyzer.analyze_conflict(
                    visual_emotions, audio_emotions
                )
            
            micro_analysis = None
            if facial_landmarks is not None:
                features = self.facial_landmarks_to_features(facial_landmarks)
                self.microexpression_detector.add_frame_features(features)
                micro_analysis = self.microexpression_detector.detect_microexpressions()
            
            results = []
            for i in range(len(predictions)):
                result = {
                    'is_suppressed': bool(predictions[i].item() == 1),
                    'suppression_confidence': float(suppression_prob[i, 1].item()),
                    'non_suppression_confidence': float(suppression_prob[i, 0].item()),
                    'suppressed_emotion': int(suppressed_emotion_pred[i].item()),
                    'suppressed_emotion_label': self.emotion_labels[min(int(suppressed_emotion_pred[i].item()), len(self.emotion_labels)-1)],
                    'suppressed_emotion_confidence': float(suppressed_emotion_prob[i, suppressed_emotion_pred[i]].item()),
                    'all_emotion_probabilities': suppressed_emotion_prob[i].cpu().numpy().tolist(),
                    'analysis_details': {}
                }
                
                if output.get('voice_tension_score') is not None:
                    result['voice_tension_score'] = float(output['voice_tension_score'])
                
                if conflict_analysis is not None:
                    result['emotion_conflict'] = conflict_analysis
                    if conflict_analysis['is_conflicting']:
                        result['is_suppressed'] = True
                        result['suppression_confidence'] = max(result['suppression_confidence'], conflict_analysis['conflict_score'])
                
                if micro_analysis is not None and micro_analysis.get('has_microexpression'):
                    result['has_microexpression'] = True
                    result['microexpression_details'] = micro_analysis
                    result['is_suppressed'] = True
                    result['suppression_confidence'] = max(result['suppression_confidence'], 
                                                           micro_analysis.get('confidence', 0.5) * 1.5)
                
                result['analysis_details'] = self._generate_suppression_analysis(result, output, i)
                
                results.append(result)
            
            return results, output
    
    def facial_landmarks_to_features(self, landmarks):
        if landmarks is None:
            return None
        
        landmarks = np.array(landmarks)
        if landmarks.ndim == 3:
            landmarks = landmarks[0]
        
        features = {
            'mouth_aspect_ratio': 0,
            'eye_closure_left': 0,
            'eye_closure_right': 0,
            'eyebrow_raise_left': 0,
            'eyebrow_raise_right': 0,
            'face_symmetry': 0.5
        }
        
        if len(landmarks) >= 68:
            mouth = landmarks[48:68]
            if len(mouth) >= 12:
                mouth_width = np.linalg.norm(mouth[0] - mouth[6])
                mouth_height = np.linalg.norm(mouth[3] - mouth[9])
                features['mouth_aspect_ratio'] = mouth_width / max(mouth_height, 1)
            
            left_eye = landmarks[36:42]
            right_eye = landmarks[42:48]
            if len(left_eye) >= 6:
                features['eye_closure_left'] = np.max(left_eye[:, 1]) - np.min(left_eye[:, 1])
            if len(right_eye) >= 6:
                features['eye_closure_right'] = np.max(right_eye[:, 1]) - np.min(right_eye[:, 1])
        
        return features
    
    def _generate_suppression_analysis(self, result, output, idx):
        analysis = {
            'emotion_conflict': {
                'score': 0.0,
                'description': '',
                'indicators': []
            },
            'voice_tension': {
                'score': 0.0,
                'description': '',
                'indicators': []
            },
            'microexpression': {
                'score': 0.0,
                'description': '',
                'indicators': []
            },
            'context_anomaly': {
                'score': 0.0,
                'description': '',
                'indicators': []
            }
        }
        
        emotion_conflict = result.get('emotion_conflict', {})
        if emotion_conflict.get('is_conflicting'):
            analysis['emotion_conflict']['score'] = emotion_conflict.get('conflict_score', 0.5)
            analysis['emotion_conflict']['description'] = f'检测到情感冲突：{emotion_conflict.get("visual_emotion")}（视觉） vs {emotion_conflict.get("audio_emotion")}（听觉）'
            analysis['emotion_conflict']['indicators'].append(f'冲突类型：{emotion_conflict.get("conflict_type")}')
            analysis['emotion_conflict']['indicators'].append('面部表情与语音情感不一致')
        else:
            analysis['emotion_conflict']['score'] = 0.1
            analysis['emotion_conflict']['description'] = '视觉与听觉情感一致'
        
        voice_tension_score = result.get('voice_tension_score', 0.5)
        analysis['voice_tension']['score'] = voice_tension_score
        
        if voice_tension_score > 0.7:
            analysis['voice_tension']['description'] = '语音紧张度较高，可能存在情绪压抑'
            analysis['voice_tension']['indicators'].append('音调变化受限')
            analysis['voice_tension']['indicators'].append('语速异常')
            analysis['voice_tension']['indicators'].append('能量波动异常')
        elif voice_tension_score > 0.4:
            analysis['voice_tension']['description'] = '语音紧张度中等'
            analysis['voice_tension']['indicators'].append('存在一定程度的抑制迹象')
        else:
            analysis['voice_tension']['description'] = '语音自然流畅'
            analysis['voice_tension']['indicators'].append('音调变化正常')
            analysis['voice_tension']['indicators'].append('语速稳定')
        
        if result.get('has_microexpression'):
            micro_details = result.get('microexpression_details', {})
            analysis['microexpression']['score'] = micro_details.get('intensity', 0.5)
            analysis['microexpression']['description'] = f'检测到微表情，类型：{micro_details.get("microexpression_type")}'
            analysis['microexpression']['indicators'].append(f'持续帧数：{micro_details.get("duration_frames")}')
            analysis['microexpression']['indicators'].append(f'强度：{micro_details.get("intensity", 0):.2f}')
            analysis['microexpression']['indicators'].append('微表情通常与情绪压抑相关')
        else:
            analysis['microexpression']['score'] = 0.0
            analysis['microexpression']['description'] = '未检测到明显微表情'
        
        emotion_probs = result.get('all_emotion_probabilities', [])
        if len(emotion_probs) > 0:
            sorted_probs = sorted(emotion_probs, reverse=True)
            if len(sorted_probs) >= 2:
                prob_diff = sorted_probs[0] - sorted_probs[1]
                if prob_diff < 0.2:
                    analysis['context_anomaly']['score'] = 0.5
                    analysis['context_anomaly']['description'] = '情感分类模糊，可能存在混合情绪'
                    analysis['context_anomaly']['indicators'].append('多个情感概率接近')
                    analysis['context_anomaly']['indicators'].append('可能存在未完全表达的情绪')
                else:
                    analysis['context_anomaly']['score'] = 0.1
                    analysis['context_anomaly']['description'] = '情感分类清晰'
        
        return analysis
    
    def add_microexpression_frame(self, facial_features):
        self.microexpression_detector.add_frame_features(facial_features)
    
    def get_microexpression_analysis(self):
        return self.microexpression_detector.detect_microexpressions()
    
    def reset_detectors(self):
        self.microexpression_detector.reset()
