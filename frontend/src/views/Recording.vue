<template>
  <div class="recording page-container">
    <h2 class="page-title">
      <i class="el-icon-video-play"></i>
      实时录制
    </h2>
    
    <el-row :gutter="20">
      <el-col :span="16">
        <div class="card-wrapper">
          <h3 class="card-title">
            <i class="el-icon-video-camera"></i>
            录制预览
          </h3>
          
          <div class="recording-container">
            <div class="video-container">
              <video 
                ref="videoElement"
                autoplay 
                muted 
                playsinline
                class="preview-video"
              >
                您的浏览器不支持视频播放
              </video>
              
              <div v-if="!hasCameraAccess && !isRecording" class="camera-placeholder">
                <i class="el-icon-video-camera"></i>
                <p>点击下方按钮开始录制</p>
              </div>
              
              <div v-if="isRecording" class="recording-indicator">
                <span class="recording-dot"></span>
                <span class="recording-text">录制中 {{ recordingTime }}</span>
              </div>
            </div>
            
            <div class="recording-controls">
              <el-button-group>
                <el-button 
                  type="success"
                  :loading="isInitializing"
                  :disabled="isRecording"
                  @click="startRecording"
                  v-if="!isRecording"
                >
                  <i class="el-icon-video-play"></i>
                  开始录制
                </el-button>
                
                <el-button 
                  type="danger"
                  @click="stopRecording"
                  v-if="isRecording"
                >
                  <i class="el-icon-video-pause"></i>
                  停止录制
                </el-button>
                
                <el-button 
                  type="warning"
                  @click="resetRecording"
                  :disabled="isRecording || isInitializing"
                >
                  <i class="el-icon-refresh"></i>
                  重置
                </el-button>
              </el-button-group>
            </div>
          </div>
        </div>
      </el-col>
      
      <el-col :span="8">
        <div class="card-wrapper">
          <h3 class="card-title">
            <i class="el-icon-setting"></i>
            录制设置
          </h3>
          
          <el-form label-position="top">
            <el-form-item label="录制类型">
              <el-radio-group v-model="recordingType">
                <el-radio label="video" border>视频+音频</el-radio>
                <el-radio label="audio" border>仅音频</el-radio>
              </el-radio-group>
            </el-form-item>
            
            <el-form-item label="视频分辨率">
              <el-select v-model="videoResolution" placeholder="请选择" style="width: 100%;">
                <el-option label="1920 x 1080 (1080p)" value="1080p" />
                <el-option label="1280 x 720 (720p)" value="720p" />
                <el-option label="640 x 480 (480p)" value="480p" />
              </el-select>
            </el-form-item>
            
            <el-form-item label="最大录制时长（秒）">
              <el-input-number 
                v-model="maxDuration" 
                :min="10" 
                :max="300"
                :step="10"
                style="width: 100%;"
              />
            </el-form-item>
            
            <el-form-item label="录制选项">
              <el-checkbox v-model="detectFakeSmile">检测假笑</el-checkbox>
              <el-checkbox v-model="detectSuppressedEmotion">检测压抑情绪</el-checkbox>
            </el-form-item>
          </el-form>
        </div>
        
        <div class="card-wrapper mt-20">
          <h3 class="card-title">
            <i class="el-icon-info"></i>
            录制状态
          </h3>
          
          <el-descriptions :column="1" border>
            <el-descriptions-item label="录制状态">
              <el-tag :type="recordingStatusType">
                {{ recordingStatusText }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="录制时长">
              {{ recordingTime }}
            </el-descriptions-item>
            <el-descriptions-item label="已录制文件">
              {{ recordedFiles.length }} 个
            </el-descriptions-item>
          </el-descriptions>
        </div>
      </el-col>
    </el-row>
    
    <div v-if="recordedFiles.length > 0" class="card-wrapper mt-20">
      <h3 class="card-title">
        <i class="el-icon-document"></i>
        已录制文件
      </h3>
      
      <el-table :data="recordedFiles" style="width: 100%;">
        <el-table-column label="文件名" prop="name" />
        <el-table-column label="类型" prop="type" width="100">
          <template slot-scope="scope">
            <el-tag :type="scope.row.type === 'video' ? 'primary' : 'success'">
              {{ scope.row.type === 'video' ? '视频' : '音频' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="时长" prop="duration" width="120" />
        <el-table-column label="大小" prop="size" width="120">
          <template slot-scope="scope">
            {{ formatFileSize(scope.row.size) }}
          </template>
        </el-table-column>
        <el-table-column label="录制时间" prop="recordedAt" width="180" />
        <el-table-column label="操作" width="200">
          <template slot-scope="scope">
            <el-button 
              type="primary" 
              size="small"
              @click="recognizeRecording(scope.row)"
              :loading="isProcessing"
            >
              识别情感
            </el-button>
            <el-button 
              type="danger" 
              size="small"
              @click="deleteRecording(scope.$index)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
    
    <div v-if="uploadProgress > 0 || isProcessing" class="progress-section mt-20">
      <el-progress 
        :percentage="uploadProgress" 
        :status="uploadProgress === 100 && !isProcessing ? 'success' : ''"
      />
      <p v-if="isProcessing" class="processing-tip">
        <i class="el-icon-loading"></i>
        正在进行情感识别分析，请稍候...
      </p>
    </div>
  </div>
</template>

<script>
export default {
  name: 'Recording',
  data() {
    return {
      recordingType: 'video',
      videoResolution: '720p',
      maxDuration: 60,
      detectFakeSmile: true,
      detectSuppressedEmotion: true,
      
      isRecording: false,
      isInitializing: false,
      isProcessing: false,
      hasCameraAccess: false,
      
      mediaStream: null,
      mediaRecorder: null,
      recordedChunks: [],
      recordingTimer: null,
      recordingStartTime: null,
      
      recordedFiles: [],
      uploadProgress: 0
    }
  },
  computed: {
    recordingTime() {
      if (!this.recordingStartTime) return '00:00'
      const elapsed = Math.floor((Date.now() - this.recordingStartTime) / 1000)
      const minutes = Math.floor(elapsed / 60).toString().padStart(2, '0')
      const seconds = (elapsed % 60).toString().padStart(2, '0')
      return `${minutes}:${seconds}`
    },
    recordingStatusType() {
      if (this.isRecording) return 'danger'
      if (this.isInitializing) return 'warning'
      return 'info'
    },
    recordingStatusText() {
      if (this.isRecording) return '录制中'
      if (this.isInitializing) return '初始化中'
      return '空闲'
    }
  },
  methods: {
    async startRecording() {
      this.isInitializing = true
      this.recordedChunks = []
      
      try {
        const constraints = this.getMediaConstraints()
        this.mediaStream = await navigator.mediaDevices.getUserMedia(constraints)
        
        const videoElement = this.$refs.videoElement
        if (videoElement) {
          videoElement.srcObject = this.mediaStream
        }
        
        this.hasCameraAccess = true
        
        const options = this.getRecorderOptions()
        this.mediaRecorder = new MediaRecorder(this.mediaStream, options)
        
        this.mediaRecorder.ondataavailable = (event) => {
          if (event.data.size > 0) {
            this.recordedChunks.push(event.data)
          }
        }
        
        this.mediaRecorder.onstop = () => {
          this.handleRecordingStop()
        }
        
        this.mediaRecorder.start()
        this.isRecording = true
        this.recordingStartTime = Date.now()
        
        this.recordingTimer = setInterval(() => {
          const elapsed = (Date.now() - this.recordingStartTime) / 1000
          if (elapsed >= this.maxDuration) {
            this.stopRecording()
          }
        }, 1000)
        
      } catch (error) {
        console.error('启动录制失败:', error)
        this.$message.error('无法访问摄像头或麦克风: ' + error.message)
      } finally {
        this.isInitializing = false
      }
    },
    
    stopRecording() {
      if (this.mediaRecorder && this.isRecording) {
        this.mediaRecorder.stop()
      }
      
      if (this.recordingTimer) {
        clearInterval(this.recordingTimer)
        this.recordingTimer = null
      }
      
      if (this.mediaStream) {
        this.mediaStream.getTracks().forEach(track => track.stop())
        this.mediaStream = null
      }
      
      this.isRecording = false
    },
    
    handleRecordingStop() {
      const mimeType = this.recordingType === 'video' ? 'video/webm' : 'audio/webm'
      const blob = new Blob(this.recordedChunks, { type: mimeType })
      
      const duration = (Date.now() - this.recordingStartTime) / 1000
      
      const fileInfo = {
        id: Date.now().toString(),
        name: `recording_${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.webm`,
        type: this.recordingType,
        blob: blob,
        size: blob.size,
        duration: this.formatDuration(duration),
        recordedAt: new Date().toLocaleString()
      }
      
      this.recordedFiles.push(fileInfo)
      
      this.$message.success('录制完成！')
    },
    
    resetRecording() {
      this.recordedChunks = []
      this.recordingStartTime = null
      this.hasCameraAccess = false
      
      const videoElement = this.$refs.videoElement
      if (videoElement) {
        videoElement.srcObject = null
      }
    },
    
    async recognizeRecording(fileInfo) {
      this.isProcessing = true
      this.uploadProgress = 30
      
      try {
        console.log('开始识别录制文件:', fileInfo.name)
        
        const mockResult = this.generateMockResult(fileInfo)
        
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
        this.$message.error('识别失败: ' + error.message)
      } finally {
        this.isProcessing = false
      }
    },
    
    deleteRecording(index) {
      this.$confirm('确定要删除这个录制文件吗？', '提示', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }).then(() => {
        this.recordedFiles.splice(index, 1)
        this.$message.success('删除成功')
      }).catch(() => {
      })
    },
    
    getMediaConstraints() {
      const constraints = {
        audio: true
      }
      
      if (this.recordingType === 'video') {
        const resolutions = {
          '1080p': { width: 1920, height: 1080 },
          '720p': { width: 1280, height: 720 },
          '480p': { width: 640, height: 480 }
        }
        
        constraints.video = {
          width: { ideal: resolutions[this.videoResolution].width },
          height: { ideal: resolutions[this.videoResolution].height },
          facingMode: 'user'
        }
      }
      
      return constraints
    },
    
    getRecorderOptions() {
      const mimeTypes = [
        'video/webm;codecs=vp9,opus',
        'video/webm;codecs=vp8,opus',
        'video/webm',
        'audio/webm;codecs=opus',
        'audio/webm'
      ]
      
      for (const mimeType of mimeTypes) {
        if (MediaRecorder.isTypeSupported(mimeType)) {
          return { mimeType }
        }
      }
      
      return {}
    },
    
    generateMockResult(fileInfo) {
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
        inputType: fileInfo.type,
        recordingInfo: {
          name: fileInfo.name,
          duration: fileInfo.duration,
          size: fileInfo.size
        },
        success: true,
        message: '识别完成',
        emotion: {
          predicted_label: randomEmotion,
          predicted_probability: probabilities[randomEmotion],
          all_probabilities: probabilities
        },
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
        }
      }
    },
    
    formatDuration(seconds) {
      const mins = Math.floor(seconds / 60)
      const secs = Math.floor(seconds % 60)
      return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
    },
    
    formatFileSize(bytes) {
      if (bytes === 0) return '0 Bytes'
      const k = 1024
      const sizes = ['Bytes', 'KB', 'MB', 'GB']
      const i = Math.floor(Math.log(bytes) / Math.log(k))
      return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
    }
  },
  beforeDestroy() {
    if (this.isRecording) {
      this.stopRecording()
    }
    if (this.recordingTimer) {
      clearInterval(this.recordingTimer)
    }
  }
}
</script>

<style lang="scss" scoped>
.recording {
  .recording-container {
    text-align: center;
    
    .video-container {
      position: relative;
      background: #000;
      border-radius: 8px;
      overflow: hidden;
      min-height: 400px;
      display: flex;
      align-items: center;
      justify-content: center;
      
      .preview-video {
        max-width: 100%;
        max-height: 480px;
        transform: scaleX(-1);
      }
      
      .camera-placeholder {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        color: #909399;
        
        i {
          font-size: 64px;
          margin-bottom: 20px;
        }
        
        p {
          font-size: 16px;
        }
      }
      
      .recording-indicator {
        position: absolute;
        top: 20px;
        left: 20px;
        display: flex;
        align-items: center;
        background: rgba(0, 0, 0, 0.7);
        padding: 8px 16px;
        border-radius: 20px;
        
        .recording-dot {
          width: 12px;
          height: 12px;
          background: #f56c6c;
          border-radius: 50%;
          margin-right: 8px;
          animation: pulse 1s infinite;
        }
        
        .recording-text {
          color: #fff;
          font-size: 14px;
          font-weight: bold;
        }
      }
    }
    
    .recording-controls {
      margin-top: 20px;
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

@keyframes pulse {
  0% {
    opacity: 1;
    transform: scale(1);
  }
  50% {
    opacity: 0.5;
    transform: scale(0.9);
  }
  100% {
    opacity: 1;
    transform: scale(1);
  }
}
</style>
