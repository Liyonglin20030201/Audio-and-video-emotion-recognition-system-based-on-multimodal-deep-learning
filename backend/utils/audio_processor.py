import librosa
import numpy as np
import torch
from typing import Optional, Tuple
import os
import soundfile as sf
from scipy import signal

class AudioProcessor:
    def __init__(self, sample_rate=16000, duration=3, n_mfcc=128, n_mels=128):
        self.sample_rate = sample_rate
        self.duration = duration
        self.n_mfcc = n_mfcc
        self.n_mels = n_mels
        self.n_fft = 2048
        self.hop_length = 512
        
        self.max_samples = int(sample_rate * duration)
        
    def load_audio(self, audio_path: str) -> Optional[Tuple[np.ndarray, int]]:
        if not os.path.exists(audio_path):
            return None
        
        try:
            y, sr = librosa.load(audio_path, sr=self.sample_rate, duration=self.duration)
            return y, sr
        except Exception as e:
            try:
                y, sr = sf.read(audio_path)
                if len(y.shape) > 1:
                    y = y.mean(axis=1)
                if sr != self.sample_rate:
                    y = librosa.resample(y, orig_sr=sr, target_sr=self.sample_rate)
                return y, self.sample_rate
            except Exception as e2:
                return None
    
    def pad_or_truncate(self, y: np.ndarray) -> np.ndarray:
        if len(y) < self.max_samples:
            padding = self.max_samples - len(y)
            y = np.pad(y, (0, padding), mode='constant')
        else:
            y = y[:self.max_samples]
        return y
    
    def extract_mfcc(self, y: np.ndarray) -> np.ndarray:
        y = self.pad_or_truncate(y)
        
        mfcc = librosa.feature.mfcc(
            y=y, 
            sr=self.sample_rate,
            n_mfcc=self.n_mfcc,
            n_fft=self.n_fft,
            hop_length=self.hop_length
        )
        
        mfcc_delta = librosa.feature.delta(mfcc)
        mfcc_delta2 = librosa.feature.delta(mfcc, order=2)
        
        features = np.concatenate([mfcc, mfcc_delta, mfcc_delta2], axis=0)
        
        return features
    
    def extract_mel_spectrogram(self, y: np.ndarray) -> np.ndarray:
        y = self.pad_or_truncate(y)
        
        mel_spec = librosa.feature.melspectrogram(
            y=y,
            sr=self.sample_rate,
            n_mels=self.n_mels,
            n_fft=self.n_fft,
            hop_length=self.hop_length
        )
        
        log_mel_spec = librosa.power_to_db(mel_spec, ref=np.max)
        
        return log_mel_spec
    
    def extract_chroma(self, y: np.ndarray) -> np.ndarray:
        y = self.pad_or_truncate(y)
        
        chroma = librosa.feature.chroma_stft(
            y=y,
            sr=self.sample_rate,
            n_fft=self.n_fft,
            hop_length=self.hop_length
        )
        
        return chroma
    
    def extract_spectral_features(self, y: np.ndarray) -> np.ndarray:
        y = self.pad_or_truncate(y)
        
        spec_cent = librosa.feature.spectral_centroid(y=y, sr=self.sample_rate)
        spec_bw = librosa.feature.spectral_bandwidth(y=y, sr=self.sample_rate)
        spec_rolloff = librosa.feature.spectral_rolloff(y=y, sr=self.sample_rate)
        zcr = librosa.feature.zero_crossing_rate(y=y)
        
        rms = librosa.feature.rms(y=y)
        
        features = np.concatenate([spec_cent, spec_bw, spec_rolloff, zcr, rms], axis=0)
        
        return features
    
    def extract_prosody_features(self, y: np.ndarray) -> np.ndarray:
        y = self.pad_or_truncate(y)
        
        pitches, magnitudes = librosa.piptrack(y=y, sr=self.sample_rate)
        pitch_mean = np.mean(pitches, axis=0)
        pitch_std = np.std(pitches, axis=0)
        
        energy = np.array([
            sum(abs(y[i:i+self.hop_length]))
            for i in range(0, len(y), self.hop_length)
        ])
        
        energy = energy[:len(pitch_mean)]
        
        features = np.stack([pitch_mean, pitch_std, energy], axis=0)
        
        return features
    
    def extract_all_features(self, y: np.ndarray) -> np.ndarray:
        mfcc = self.extract_mfcc(y)
        mel_spec = self.extract_mel_spectrogram(y)
        chroma = self.extract_chroma(y)
        spectral = self.extract_spectral_features(y)
        prosody = self.extract_prosody_features(y)
        
        max_length = max(mfcc.shape[1], mel_spec.shape[1], chroma.shape[1], 
                        spectral.shape[1], prosody.shape[1])
        
        def pad_features(f, max_len):
            if f.shape[1] < max_len:
                return np.pad(f, ((0, 0), (0, max_len - f.shape[1])), mode='constant')
            return f[:, :max_len]
        
        mfcc = pad_features(mfcc, max_length)
        mel_spec = pad_features(mel_spec, max_length)
        chroma = pad_features(chroma, max_length)
        spectral = pad_features(spectral, max_length)
        prosody = pad_features(prosody, max_length)
        
        all_features = np.concatenate([mfcc, mel_spec, chroma, spectral, prosody], axis=0)
        
        return all_features
    
    def prepare_lstm_input(self, audio_path: str) -> torch.Tensor:
        audio_data = self.load_audio(audio_path)
        if audio_data is None:
            return torch.zeros(1, 100, self.n_mfcc * 3)
        
        y, sr = audio_data
        features = self.extract_mfcc(y)
        
        features = features.T
        
        features = torch.from_numpy(features).float()
        
        return features.unsqueeze(0)
    
    def prepare_transformer_input(self, audio_path: str) -> torch.Tensor:
        return self.prepare_lstm_input(audio_path)
    
    def get_audio_info(self, audio_path: str) -> dict:
        audio_data = self.load_audio(audio_path)
        if audio_data is None:
            return {}
        
        y, sr = audio_data
        
        info = {
            'sample_rate': sr,
            'duration': len(y) / sr,
            'samples': len(y),
            'rms': float(np.sqrt(np.mean(y**2))),
            'zcr': float(np.mean(librosa.feature.zero_crossing_rate(y))),
            'energy': float(np.sum(y**2))
        }
        
        return info
