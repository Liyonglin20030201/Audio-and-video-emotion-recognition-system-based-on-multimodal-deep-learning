import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'emotion-recognition-secret-key-2024'
    
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
    MAX_CONTENT_LENGTH = 500 * 1024 * 1024
    
    ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'avi', 'mov', 'wmv', 'flv', 'mkv'}
    ALLOWED_AUDIO_EXTENSIONS = {'mp3', 'wav', 'flac', 'aac', 'ogg'}
    
    VIDEO_SAMPLE_RATE = 30
    AUDIO_SAMPLE_RATE = 16000
    
    MODEL_INPUT_SIZE = (224, 224)
    VIDEO_FRAMES = 16
    AUDIO_DURATION = 3
    
    EMOTION_LABELS = ['中性', '开心', '悲伤', '愤怒', '恐惧', '惊讶', '厌恶', '假笑', '压抑']
    
    USE_CUDA = False
