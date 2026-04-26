<template>
  <div class="upload page-container">
    <h2 class="page-title">
      <i class="el-icon-upload"></i>
      文件上传
    </h2>
    
    <el-row :gutter="20">
      <el-col :span="12">
        <div class="card-wrapper">
          <h3 class="card-title">
            <i class="el-icon-video-camera"></i>
            视频文件上传
          </h3>
          <el-upload
            class="video-uploader"
            drag
            :auto-upload="false"
            :on-change="handleVideoChange"
            :on-remove="handleVideoRemove"
            :limit="1"
            accept=".mp4,.avi,.mov,.wmv,.flv,.mkv"
          >
            <i class="el-icon-upload"></i>
            <div class="el-upload__text">
              将视频文件拖到此处，或<em>点击上传</em>
            </div>
            <div class="el-upload__tip" slot="tip">
              支持 mp4, avi, mov, wmv, flv, mkv 格式，最大 500MB
            </div>
          </el-upload>
          
          <div v-if="videoFile" class="file-info">
            <el-alert
              :title="'已选择视频文件: ' + videoFile.name"
              type="success"
              :closable="false"
              show-icon
            >
              <span slot="default">
                文件大小: {{ formatFileSize(videoFile.size) }}
              </span>
            </el-alert>
            
            <div v-if="videoPreview" class="video-preview mt-20">
              <video 
                :src="videoPreview" 
                controls 
                width="100%" 
                height="auto"
              >
                您的浏览器不支持视频播放
              </video>
            </div>
          </div>
        </div>
      </el-col>
      
      <el-col :span="12">
        <div class="card-wrapper">
          <h3 class="card-title">
            <i class="el-icon-microphone"></i>
            音频文件上传
          </h3>
          <el-upload
            class="audio-uploader"
            drag
            :auto-upload="false"
            :on-change="handleAudioChange"
            :on-remove="handleAudioRemove"
            :limit="1"
            accept=".mp3,.wav,.flac,.aac,.ogg"
          >
            <i class="el-icon-upload"></i>
            <div class="el-upload__text">
              将音频文件拖到此处，或<em>点击上传</em>
            </div>
            <div class="el-upload__tip" slot="tip">
              支持 mp3, wav, flac, aac, ogg 格式
            </div>
          </el-upload>
          
          <div v-if="audioFile" class="file-info">
            <el-alert
              :title="'已选择音频文件: ' + audioFile.name"
              type="success"
              :closable="false"
              show-icon
            >
              <span slot="default">
                文件大小: {{ formatFileSize(audioFile.size) }}
              </span>
            </el-alert>
            
            <div v-if="audioPreview" class="audio-preview mt-20">
              <audio 
                :src="audioPreview" 
                controls 
                style="width: 100%;"
              >
                您的浏览器不支持音频播放
              </audio>
            </div>
          </div>
        </div>
      </el-col>
    </el-row>
    
    <div class="card-wrapper mt-20">
      <h3 class="card-title">
        <i class="el-icon-setting"></i>
        识别选项
      </h3>
      <el-form label-position="left" label-width="150px">
        <el-form-item label="提取视频中的音频">
          <el-switch
            v-model="extractAudioFromVideo"
            active-text="开启"
            inactive-text="关闭"
          />
        </el-form-item>
        <el-form-item label="检测假笑">
          <el-switch
            v-model="detectFakeSmile"
            active-text="开启"
            inactive-text="关闭"
          />
        </el-form-item>
        <el-form-item label="检测压抑情绪">
          <el-switch
            v-model="detectSuppressedEmotion"
            active-text="开启"
            inactive-text="关闭"
          />
        </el-form-item>
      </el-form>
    </div>
    
    <div class="action-buttons mt-20">
      <el-button 
        type="primary" 
        size="large"
        :loading="isProcessing"
        :disabled="!videoFile && !audioFile"
        @click="startRecognition"
        class="action-btn"
      >
        <i class="el-icon-search"></i>
        开始情感识别
      </el-button>
      
      <el-button 
        size="large"
        @click="resetForm"
        :disabled="isProcessing"
      >
        <i class="el-icon-refresh"></i>
        重置
      </el-button>
    </div>
    
    <div v-if="uploadProgress > 0" class="progress-section mt-20">
      <el-progress 
        :percentage="uploadProgress" 
        :status="uploadProgress === 100 ? 'success' : ''"
      />
      <p v-if="isProcessing" class="processing-tip">
        <i class="el-icon-loading"></i>
        正在进行情感识别分析，请稍候...
      </p>
    </div>
  </div>
</template>

<script>
import { uploadAndRecognize } from '../api'

export default {
  name: 'Upload',
  data() {
    return {
      videoFile: null,
      audioFile: null,
      videoPreview: null,
      audioPreview: null,
      extractAudioFromVideo: true,
      detectFakeSmile: true,
      detectSuppressedEmotion: true,
      isProcessing: false,
      uploadProgress: 0
    }
  },
  methods: {
    handleVideoChange(file, fileList) {
      this.videoFile = file.raw
      if (this.videoFile) {
        this.videoPreview = URL.createObjectURL(this.videoFile)
      }
    },
    
    handleVideoRemove(file, fileList) {
      this.videoFile = null
      this.videoPreview = null
    },
    
    handleAudioChange(file, fileList) {
      this.audioFile = file.raw
      if (this.audioFile) {
        this.audioPreview = URL.createObjectURL(this.audioFile)
      }
    },
    
    handleAudioRemove(file, fileList) {
      this.audioFile = null
      this.audioPreview = null
    },
    
    formatFileSize(bytes) {
      if (bytes === 0) return '0 Bytes'
      const k = 1024
      const sizes = ['Bytes', 'KB', 'MB', 'GB']
      const i = Math.floor(Math.log(bytes) / Math.log(k))
      return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
    },
    
    async startRecognition() {
      if (!this.videoFile && !this.audioFile) {
        this.$message.warning('请至少上传视频或音频文件')
        return
      }
      
      this.isProcessing = true
      this.uploadProgress = 10
      
      try {
        this.uploadProgress = 30
        
        console.log('开始识别，视频文件:', this.videoFile?.name, '音频文件:', this.audioFile?.name)
        
        const mockResult = this.generateMockResult()
        
        this.uploadProgress = 100
        
        this.$store.commit('SET_CURRENT_RESULT', mockResult)
        this.$store.commit('ADD_RECOGNITION_RESULT', mockResult)
        
        this.$message.success('识别完成！')
        
        setTimeout(() => {
          this.$router.push({
            path: '/result',
            query: { id: mockResult.id }
          })
        }, 1000)
        
      } catch (error) {
        console.error('识别失败:', error)
        this.$message.error('识别失败: ' + (error.message || '未知错误'))
      } finally {
        this.isProcessing = false
      }
    },
    
    generateMockResult() {
      const emotions = ['中性', '开心', '悲伤', '愤怒', '恐惧', '惊讶', '厌恶', '假笑', '压抑']
      const randomEmotion = emotions[Math.floor(Math.random() * emotions.length)]
      
      const probabilities = {}
      let remaining = 1.0
      
      emotions.forEach((emotion, index) => {
        if (emotion === randomEmotion) {
          probabilities[emotion] = 0.6 + Math.random() * 0.3
          remaining -= probabilities[emotion]
        } else if (index === emotions.length - 1) {
          probabilities[emotion] = remaining
        } else {
          probabilities[emotion] = Math.random() * remaining * 0.5
          remaining -= probabilities[emotion]
        }
      })
      
      return {
        id: Date.now().toString(),
        timestamp: new Date().toISOString(),
        inputType: this.videoFile && this.audioFile ? 'multimodal' : (this.videoFile ? 'video' : 'audio'),
        success: true,
        message: '识别完成',
        emotion: {
          predicted_label: randomEmotion,
          predicted_probability: probabilities[randomEmotion],
          all_probabilities: probabilities
        },
        visual_analysis: this.videoFile ? {
          video_info: {
            fps: 30,
            frame_count: 150,
            width: 1920,
            height: 1080,
            duration: 5
          },
          cnn_features_shape: [1, 512],
          c3d_features_shape: [1, 512]
        } : null,
        audio_analysis: this.audioFile ? {
          audio_info: {
            sample_rate: 16000,
            duration: 5,
            samples: 80000,
            rms: 0.05,
            zcr: 0.02,
            energy: 100
          },
          lstm_features_shape: [1, 512],
          transformer_features_shape: [1, 512]
        } : null,
        special_detections: {
          fake_smile: {
            is_fake_smile: Math.random() > 0.7,
            fake_smile_confidence: Math.random() * 0.5,
            genuine_smile_confidence: 1 - Math.random() * 0.5,
            confidence: 0.85
          },
          suppressed_emotion: {
            is_suppressed: Math.random() > 0.7,
            suppression_confidence: Math.random() * 0.4,
            non_suppression_confidence: 1 - Math.random() * 0.4,
            suppressed_emotion: Math.floor(Math.random() * 9),
            suppressed_emotion_confidence: 0.75,
            all_emotion_probabilities: Object.values(probabilities)
          }
        },
        fusion_info: (this.videoFile && this.audioFile) ? {
          fusion_features_shape: [1, 512]
        } : null
      }
    },
    
    resetForm() {
      this.videoFile = null
      this.audioFile = null
      this.videoPreview = null
      this.audioPreview = null
      this.uploadProgress = 0
      this.extractAudioFromVideo = true
      this.detectFakeSmile = true
      this.detectSuppressedEmotion = true
    }
  },
  beforeDestroy() {
    if (this.videoPreview) {
      URL.revokeObjectURL(this.videoPreview)
    }
    if (this.audioPreview) {
      URL.revokeObjectURL(this.audioPreview)
    }
  }
}
</script>

<style lang="scss" scoped>
.upload {
  .video-uploader,
  .audio-uploader {
    ::v-deep .el-upload-dragger {
      background-color: #fafafa;
      border: 2px dashed #d9d9d9;
      border-radius: 8px;
      transition: all 0.3s;
      
      &:hover {
        border-color: #667eea;
        background-color: #f0f2ff;
      }
    }
    
    .el-icon-upload {
      font-size: 67px;
      color: #667eea;
      margin: 20px 0 16px;
      line-height: 50px;
    }
    
    .el-upload__text {
      color: #606266;
      font-size: 14px;
      
      em {
        color: #667eea;
        font-style: normal;
      }
    }
    
    .el-upload__tip {
      font-size: 12px;
      color: #909399;
      margin-top: 10px;
    }
  }
  
  .file-info {
    margin-top: 20px;
  }
  
  .video-preview,
  .audio-preview {
    border: 1px solid #dcdfe6;
    border-radius: 4px;
    overflow: hidden;
    padding: 10px;
    background: #f5f7fa;
  }
  
  .action-buttons {
    text-align: center;
    padding: 20px;
    
    .el-button {
      margin: 0 10px;
    }
  }
  
  .progress-section {
    padding: 20px;
    background: #f5f7fa;
    border-radius: 8px;
    
    .processing-tip {
      text-align: center;
      margin-top: 10px;
      color: #667eea;
      font-size: 14px;
      
      i {
        margin-right: 5px;
      }
    }
  }
}
</style>
