import torch
import torch.nn.functional as F
import numpy as np
import os
from typing import Optional, Dict, Any, Tuple

from models import (
    CNNModel, C3DModel, LSTMModel, TransformerModel,
    FeatureFusion, FakeSmileDetector, SuppressedEmotionDetector
)
from utils import VideoProcessor, AudioProcessor

class EmotionRecognitionService:
    def __init__(self, config=None):
        self.config = config or type('Config', (), {
            'MODEL_INPUT_SIZE': (224, 224),
            'VIDEO_FRAMES': 16,
            'AUDIO_DURATION': 3,
            'EMOTION_LABELS': ['中性', '开心', '悲伤', '愤怒', '恐惧', '惊讶', '厌恶', '假笑', '压抑'],
            'USE_CUDA': False
        })
        
        self.device = torch.device('cuda' if self.config.USE_CUDA and torch.cuda.is_available() else 'cpu')
        
        self.emotion_labels = self.config.EMOTION_LABELS
        
        self._init_models()
        self._init_processors()
        
    def _init_models(self):
        self.cnn_model = CNNModel(
            input_channels=3,
            num_classes=len(self.emotion_labels),
            feature_dim=512
        ).to(self.device)
        self.cnn_model.eval()
        
        self.c3d_model = C3DModel(
            input_channels=3,
            num_classes=len(self.emotion_labels),
            feature_dim=512
        ).to(self.device)
        self.c3d_model.eval()
        
        self.lstm_model = LSTMModel(
            input_size=384,
            hidden_size=256,
            num_layers=2,
            num_classes=len(self.emotion_labels),
            feature_dim=512
        ).to(self.device)
        self.lstm_model.eval()
        
        self.transformer_model = TransformerModel(
            input_size=384,
            d_model=256,
            nhead=8,
            num_encoder_layers=4,
            dim_feedforward=1024,
            num_classes=len(self.emotion_labels),
            feature_dim=512
        ).to(self.device)
        self.transformer_model.eval()
        
        self.fusion_model = FeatureFusion(
            visual_dim=1024,
            audio_dim=1024,
            hidden_dim=512,
            num_classes=len(self.emotion_labels)
        ).to(self.device)
        self.fusion_model.eval()
        
        self.fake_smile_detector = FakeSmileDetector(
            feature_dim=1024,
            hidden_dim=256
        ).to(self.device)
        self.fake_smile_detector.eval()
        
        self.suppressed_detector = SuppressedEmotionDetector(
            feature_dim=1024,
            hidden_dim=256,
            num_emotions=len(self.emotion_labels)
        ).to(self.device)
        self.suppressed_detector.eval()
        
    def _init_processors(self):
        self.video_processor = VideoProcessor(
            target_size=self.config.MODEL_INPUT_SIZE,
            max_frames=self.config.VIDEO_FRAMES
        )
        
        self.audio_processor = AudioProcessor(
            sample_rate=16000,
            duration=self.config.AUDIO_DURATION
        )
        
    def extract_visual_features(self, video_path: str) -> Dict[str, torch.Tensor]:
        cnn_input = self.video_processor.prepare_cnn_input(video_path).to(self.device)
        cnn_features = self.cnn_model.extract_features(cnn_input)
        
        c3d_input = self.video_processor.prepare_3dcnn_input(video_path).to(self.device)
        c3d_features = self.c3d_model.extract_features(c3d_input)
        
        combined_visual = torch.cat([cnn_features, c3d_features], dim=-1)
        
        return {
            'cnn_features': cnn_features,
            'c3d_features': c3d_features,
            'combined_visual': combined_visual
        }
    
    def extract_audio_features(self, audio_path: str) -> Dict[str, torch.Tensor]:
        lstm_input = self.audio_processor.prepare_lstm_input(audio_path).to(self.device)
        lstm_features = self.lstm_model.extract_features(lstm_input)
        
        transformer_input = self.audio_processor.prepare_transformer_input(audio_path).to(self.device)
        transformer_features = self.transformer_model.extract_features(transformer_input)
        
        combined_audio = torch.cat([lstm_features, transformer_features], dim=-1)
        
        return {
            'lstm_features': lstm_features,
            'transformer_features': transformer_features,
            'combined_audio': combined_audio
        }
    
    def recognize_emotion(
        self, 
        video_path: Optional[str] = None,
        audio_path: Optional[str] = None,
        detect_fake_smile: bool = True,
        detect_suppressed: bool = True
    ) -> Dict[str, Any]:
        result = {
            'success': False,
            'message': '',
            'emotion': {},
            'visual_analysis': {},
            'audio_analysis': {},
            'special_detections': {}
        }
        
        try:
            visual_features = None
            audio_features = None
            
            if video_path and os.path.exists(video_path):
                video_info = self.video_processor.get_video_info(video_path)
                result['visual_analysis']['video_info'] = video_info
                
                visual_feat = self.extract_visual_features(video_path)
                visual_features = visual_feat['combined_visual']
                
                result['visual_analysis']['cnn_features_shape'] = list(visual_feat['cnn_features'].shape)
                result['visual_analysis']['c3d_features_shape'] = list(visual_feat['c3d_features'].shape)
                
                if detect_fake_smile:
                    fake_smile_results, _ = self.fake_smile_detector.detect(visual_features)
                    result['special_detections']['fake_smile'] = fake_smile_results[0]
            
            if audio_path and os.path.exists(audio_path):
                audio_info = self.audio_processor.get_audio_info(audio_path)
                result['audio_analysis']['audio_info'] = audio_info
                
                audio_feat = self.extract_audio_features(audio_path)
                audio_features = audio_feat['combined_audio']
                
                result['audio_analysis']['lstm_features_shape'] = list(audio_feat['lstm_features'].shape)
                result['audio_analysis']['transformer_features_shape'] = list(audio_feat['transformer_features'].shape)
            
            if visual_features is not None and audio_features is not None:
                fusion_output = self.fusion_model.predict(visual_features, audio_features)
                
                predictions = fusion_output['predictions'].cpu().numpy()
                probabilities = fusion_output['probabilities'].cpu().numpy()
                
                predicted_label = self.emotion_labels[predictions[0]]
                predicted_prob = float(probabilities[0][predictions[0]])
                
                result['emotion'] = {
                    'predicted_label': predicted_label,
                    'predicted_probability': predicted_prob,
                    'all_probabilities': {
                        label: float(prob) 
                        for label, prob in zip(self.emotion_labels, probabilities[0])
                    }
                }
                
                if detect_suppressed:
                    suppressed_results, _ = self.suppressed_detector.detect(
                        visual_features, 
                        audio_features,
                        torch.from_numpy(probabilities).to(self.device)
                    )
                    result['special_detections']['suppressed_emotion'] = suppressed_results[0]
                
                result['fusion_info'] = {
                    'fusion_features_shape': list(fusion_output['fusion_features'].shape)
                }
                
            elif visual_features is not None:
                with torch.no_grad():
                    cnn_logits, _ = self.cnn_model(visual_feat['cnn_features'].unsqueeze(0) if visual_feat['cnn_features'].dim() == 1 else visual_feat['cnn_features'])
                    cnn_probs = F.softmax(cnn_logits, dim=-1)
                    cnn_pred = torch.argmax(cnn_probs, dim=-1)
                    
                    result['emotion'] = {
                        'predicted_label': self.emotion_labels[cnn_pred[0].item()],
                        'predicted_probability': float(cnn_probs[0][cnn_pred[0]].item()),
                        'all_probabilities': {
                            label: float(prob)
                            for label, prob in zip(self.emotion_labels, cnn_probs[0].cpu().numpy())
                        },
                        'modality': 'video_only'
                    }
                    
            elif audio_features is not None:
                with torch.no_grad():
                    lstm_logits, _, _ = self.lstm_model(audio_feat['lstm_features'].unsqueeze(0) if audio_feat['lstm_features'].dim() == 1 else audio_feat['lstm_features'])
                    lstm_probs = F.softmax(lstm_logits, dim=-1)
                    lstm_pred = torch.argmax(lstm_probs, dim=-1)
                    
                    result['emotion'] = {
                        'predicted_label': self.emotion_labels[lstm_pred[0].item()],
                        'predicted_probability': float(lstm_probs[0][lstm_pred[0]].item()),
                        'all_probabilities': {
                            label: float(prob)
                            for label, prob in zip(self.emotion_labels, lstm_probs[0].cpu().numpy())
                        },
                        'modality': 'audio_only'
                    }
            else:
                result['message'] = '未提供有效的视频或音频输入'
                return result
            
            result['success'] = True
            result['message'] = '情感识别完成'
            
        except Exception as e:
            result['message'] = f'识别过程中出现错误: {str(e)}'
            import traceback
            result['error_details'] = traceback.format_exc()
        
        return result
    
    def recognize_from_combined(
        self,
        video_path: str,
        audio_path: Optional[str] = None,
        extract_audio_from_video: bool = True
    ) -> Dict[str, Any]:
        if audio_path is None and extract_audio_from_video:
            audio_path = self._extract_audio_from_video(video_path)
        
        return self.recognize_emotion(
            video_path=video_path,
            audio_path=audio_path
        )
    
    def _extract_audio_from_video(self, video_path: str) -> Optional[str]:
        try:
            from moviepy.editor import VideoFileClip
            
            video = VideoFileClip(video_path)
            
            if video.audio is None:
                return None
            
            audio_path = video_path.rsplit('.', 1)[0] + '_extracted.wav'
            video.audio.write_audiofile(audio_path, logger=None)
            video.close()
            
            return audio_path
        except Exception as e:
            print(f'从视频提取音频失败: {e}')
            return None
