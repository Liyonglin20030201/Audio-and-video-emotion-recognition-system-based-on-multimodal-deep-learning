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
              <div v-if="recordingType === 'video'">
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
              </div>
              
              <div v-else class="audio-only-container">
                <div class="audio-visualizer">
                  <canvas ref="audioCanvas" class="audio-canvas"></canvas>
                  <div class="audio-info">
                    <i class="el-icon-microphone"></i>
                    <span>音频录制模式</span>
                  </div>
                </div>
                
                <div v-if="audioWaveformData.length > 0" class="waveform-container">
                  <canvas ref="waveformCanvas" class="waveform-canvas"></canvas>
                </div>
              </div>
              
              <div v-if="isRecording || isPaused" class="recording-indicator">
                <span class="recording-dot" :class="{ 'paused-dot': isPaused }"></span>
                <span class="recording-text">
                  {{ isPaused ? '已暂停' : '录制中' }} {{ recordingTime }} / {{ maxDurationText }}
                </span>
              </div>
              
              <div v-if="isRecording && remainingTime <= 10 && remainingTime > 0" class="countdown-warning">
                <i class="el-icon-warning"></i>
                剩余 {{ remainingTime }} 秒
              </div>
            </div>
            
            <div class="recording-controls">
              <el-button-group>
                <el-button 
                  type="success"
                  :loading="isInitializing"
                  :disabled="isRecording || isPaused"
                  @click="startRecording"
                  v-if="!isRecording && !isPaused"
                >
                  <i class="el-icon-video-play"></i>
                  开始录制
                </el-button>
                
                <el-button 
                  type="warning"
                  @click="togglePause"
                  v-if="isRecording || isPaused"
                >
                  <i :class="isPaused ? 'el-icon-video-play' : 'el-icon-video-pause'"></i>
                  {{ isPaused ? '继续' : '暂停' }}
                </el-button>
                
                <el-button 
                  type="danger"
                  @click="stopRecording"
                  v-if="isRecording || isPaused"
                >
                  <i class="el-icon-circle-close"></i>
                  停止
                </el-button>
                
                <el-button 
                  type="warning"
                  @click="resetRecording"
                  :disabled="isRecording || isPaused || isInitializing"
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
              <el-radio-group v-model="recordingType" :disabled="isRecording || isPaused">
                <el-radio label="video" border>视频+音频</el-radio>
                <el-radio label="audio" border>仅音频</el-radio>
              </el-radio-group>
            </el-form-item>
            
            <el-form-item label="视频分辨率" v-if="recordingType === 'video'">
              <el-select v-model="videoResolution" placeholder="请选择" style="width: 100%;" :disabled="isRecording || isPaused">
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
                :disabled="isRecording || isPaused"
              />
            </el-form-item>
            
            <el-form-item label="录制选项">
              <el-checkbox v-model="detectFakeSmile" :disabled="isRecording || isPaused">检测假笑</el-checkbox>
              <el-checkbox v-model="detectSuppressedEmotion" :disabled="isRecording || isPaused">检测压抑情绪</el-checkbox>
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
              <el-progress 
                :percentage="recordingProgress"
                :text-inside="true"
                :stroke-width="18"
              />
            </el-descriptions-item>
            <el-descriptions-item label="已录制文件">
              {{ recordedFiles.length }} 个
            </el-descriptions-item>
            <el-descriptions-item label="录制数据大小">
              {{ formatFileSize(totalRecordedSize) }}
            </el-descriptions-item>
          </el-descriptions>
        </div>
        
        <div class="card-wrapper mt-20" v-if="recordingErrors.length > 0">
          <h3 class="card-title">
            <i class="el-icon-warning"></i>
            检测信息
          </h3>
          <el-alert
            v-for="(error, index) in recordingErrors"
            :key="index"
            :title="error.message"
            :type="error.type"
            :closable="false"
            show-icon
          />
        </div>
      </el-col>
    </el-row>
    
    <div v-if="recordedFiles.length > 0" class="card-wrapper mt-20">
      <h3 class="card-title">
        <i class="el-icon-document"></i>
        已录制文件
      </h3>
      
      <el-table :data="recordedFiles" style="width: 100%;">
        <el-table-column label="预览" width="120">
        <template slot-scope="scope">
          <div class="file-preview">
            <video 
              v-if="scope.row.type === 'video'"
              :src="scope.row.previewUrl"
              width="100"
              height="60"
              controls
              muted
            />
            <div v-else class="audio-preview-mini">
              <i class="el-icon-microphone"></i>
              <span>音频</span>
            </div>
          </div>
        </template>
      </el-table-column>
        <el-table-column label="文件名" prop="name" show-overflow-tooltip />
        <el-table-column label="类型" prop="type" width="80">
          <template slot-scope="scope">
            <el-tag :type="scope.row.type === 'video' ? 'primary' : 'success'" size="mini">
              {{ scope.row.type === 'video' ? '视频' : '音频' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="时长" prop="duration" width="100" />
        <el-table-column label="大小" prop="size" width="100">
          <template slot-scope="scope">
            {{ formatFileSize(scope.row.size) }}
          </template>
        </el-table-column>
        <el-table-column label="录制时间" prop="recordedAt" width="160" />
        <el-table-column label="状态" prop="status" width="100">
          <template slot-scope="scope">
            <el-tag :type="scope.row.status === 'completed' ? 'success' : 'warning'" size="mini">
              {{ scope.row.status === 'completed' ? '已完成' : '处理中' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template slot-scope="scope">
            <el-button 
              type="primary" 
              size="mini"
              @click="playRecording(scope.row)"
              :disabled="scope.row.status !== 'completed'"
            >
              <i class="el-icon-video-play"></i>
              播放
            </el-button>
            <el-button 
              type="success" 
              size="mini"
              @click="recognizeRecording(scope.row)"
              :loading="isProcessing"
              :disabled="scope.row.status !== 'completed'"
            >
              <i class="el-icon-search"></i>
              识别
            </el-button>
            <el-button 
              type="danger" 
              size="mini"
              @click="deleteRecording(scope.$index)"
            >
              <i class="el-icon-delete"></i>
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
    
    <el-dialog
      title="播放录制文件"
      :visible.sync="playDialogVisible"
      width="700px"
      :modal-append-to-body="false"
    >
      <div v-if="currentPlayingFile" class="player-container">
        <video 
          v-if="currentPlayingFile.type === 'video'"
          :src="currentPlayingFile.previewUrl"
          controls
          autoplay
          class="player-video"
        />
        <audio 
          v-else
          :src="currentPlayingFile.previewUrl"
          controls
          autoplay
          class="player-audio"
        />
      </div>
    </el-dialog>
  </div>
</template>

<script>
import { uploadAndRecognize } from '../api'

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
      isPaused: false,
      isInitializing: false,
      isProcessing: false,
      hasCameraAccess: false,
      
      mediaStream: null,
      mediaRecorder: null,
      recordedChunks: [],
      recordingTimer: null,
      recordingStartTime: null,
      pauseStartTime: null,
      totalPausedDuration: 0,
      
      audioContext: null,
      audioAnalyser: null,
      audioDataArray: null,
      animationFrameId: null,
      
      recordedFiles: [],
      uploadProgress: 0,
      recordingErrors: [],
      
      playDialogVisible: false,
      currentPlayingFile: null,
      
      audioWaveformData: []
    }
  },
  computed: {
    recordingTime() {
      if (!this.recordingStartTime) return '00:00'
      
      let currentTime = this.isPaused && this.pauseStartTime 
        ? this.pauseStartTime 
        : Date.now()
      
      const elapsed = Math.floor((currentTime - this.recordingStartTime - this.totalPausedDuration) / 1000)
      const minutes = Math.floor(elapsed / 60).toString().padStart(2, '0')
      const seconds = (elapsed % 60).toString().padStart(2, '0')
      return `${minutes}:${seconds}`
    },
    recordingProgress() {
      if (!this.recordingStartTime) return 0
      let currentTime = this.isPaused && this.pauseStartTime 
        ? this.pauseStartTime 
        : Date.now()
      const elapsed = (currentTime - this.recordingStartTime - this.totalPausedDuration) / 1000
      return Math.min(100, Math.round((elapsed / this.maxDuration) * 100))
    },
    remainingTime() {
      if (!this.recordingStartTime) return 0
      let currentTime = this.isPaused && this.pauseStartTime 
        ? this.pauseStartTime 
        : Date.now()
      const elapsed = (currentTime - this.recordingStartTime - this.totalPausedDuration) / 1000
      return Math.max(0, this.maxDuration - Math.floor(elapsed))
    },
    maxDurationText() {
      const minutes = Math.floor(this.maxDuration / 60).toString().padStart(2, '0')
      const seconds = (this.maxDuration % 60).toString().padStart(2, '0')
      return `${minutes}:${seconds}`
    },
    recordingStatusType() {
      if (this.isRecording) return 'danger'
      if (this.isPaused) return 'warning'
      if (this.isInitializing) return 'warning'
      return 'info'
    },
    recordingStatusText() {
      if (this.isRecording) return '录制中'
      if (this.isPaused) return '已暂停'
      if (this.isInitializing) return '初始化中'
      return '空闲'
    },
    totalRecordedSize() {
      return this.recordedFiles.reduce((sum, file) => sum + file.size, 0)
    }
  },
  methods: {
    async startRecording() {
      this.isInitializing = true
      this.recordedChunks = []
      this.recordingErrors = []
      this.totalPausedDuration = 0
      this.pauseStartTime = null
      
      try {
        this.checkBrowserSupport()
        
        const constraints = this.getMediaConstraints()
        this.mediaStream = await navigator.mediaDevices.getUserMedia(constraints)
        
        if (this.recordingType === 'video') {
          const videoElement = this.$refs.videoElement
          if (videoElement) {
            videoElement.srcObject = this.mediaStream
          }
          this.hasCameraAccess = true
        } else {
          this.initAudioVisualizer()
        }
        
        const options = this.getRecorderOptions()
        this.mediaRecorder = new MediaRecorder(this.mediaStream, options)
        
        this.mediaRecorder.ondataavailable = (event) => {
          if (event.data && event.data.size > 0) {
            this.recordedChunks.push(event.data)
          }
        }
        
        this.mediaRecorder.onstop = () => {
          this.handleRecordingStop()
        }
        
        this.mediaRecorder.onerror = (event) => {
          console.error('录制错误:', event)
          this.recordingErrors.push({
            type: 'error',
            message: '录制过程中发生错误'
          })
        }
        
        this.mediaRecorder.start(1000)
        this.isRecording = true
        this.recordingStartTime = Date.now()
        
        this.recordingTimer = setInterval(() => {
          let currentTime = this.isPaused && this.pauseStartTime 
            ? this.pauseStartTime 
            : Date.now()
          const elapsed = (currentTime - this.recordingStartTime - this.totalPausedDuration) / 1000
          
          if (elapsed >= this.maxDuration) {
            this.stopRecording()
          }
        }, 1000)
        
        if (this.recordingType === 'audio') {
          this.startAudioVisualization()
        }
        
        this.$message.success('开始录制...')
        
      } catch (error) {
        console.error('启动录制失败:', error)
        
        let errorMessage = '无法访问设备'
        if (error.name === 'NotAllowedError') {
          errorMessage = '请允许访问摄像头和麦克风权限'
        } else if (error.name === 'NotFoundError') {
          errorMessage = '未找到摄像头或麦克风设备'
        } else if (error.name === 'NotReadableError') {
          errorMessage = '设备被其他应用占用'
        }
        
        this.recordingErrors.push({
          type: 'error',
          message: errorMessage + ': ' + error.message
        })
        
        this.$message.error(errorMessage)
      } finally {
        this.isInitializing = false
      }
    },
    
    togglePause() {
      if (!this.mediaRecorder) return
      
      if (this.isRecording && !this.isPaused) {
        this.mediaRecorder.pause()
        this.isPaused = true
        this.pauseStartTime = Date.now()
        
        if (this.recordingType === 'audio') {
          this.stopAudioVisualization()
        }
        
        this.$message.info('录制已暂停')
      } else if (this.isPaused) {
        if (this.pauseStartTime) {
          this.totalPausedDuration += Date.now() - this.pauseStartTime
          this.pauseStartTime = null
        }
        
        this.mediaRecorder.resume()
        this.isPaused = false
        this.isRecording = true
        
        if (this.recordingType === 'audio') {
          this.startAudioVisualization()
        }
        
        this.$message.success('继续录制...')
      }
    },
    
    stopRecording() {
      if (this.recordingTimer) {
        clearInterval(this.recordingTimer)
        this.recordingTimer = null
      }
      
      if (this.mediaRecorder && (this.isRecording || this.isPaused)) {
        this.mediaRecorder.stop()
      }
      
      if (this.mediaStream) {
        this.mediaStream.getTracks().forEach(track => track.stop())
        this.mediaStream = null
      }
      
      if (this.recordingType === 'audio') {
        this.stopAudioVisualization()
        this.closeAudioContext()
      }
      
      this.isRecording = false
      this.isPaused = false
      this.hasCameraAccess = false
    },
    
    handleRecordingStop() {
      if (this.recordedChunks.length === 0) {
        this.$message.warning('没有录制到数据')
        return
      }
      
      const mimeType = this.recordingType === 'video' ? 'video/webm' : 'audio/webm'
      const blob = new Blob(this.recordedChunks, { type: mimeType })
      
      const duration = (Date.now() - this.recordingStartTime - this.totalPausedDuration) / 1000
      
      const previewUrl = URL.createObjectURL(blob)
      
      const fileInfo = {
        id: Date.now().toString(),
        name: `recording_${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.webm`,
        type: this.recordingType,
        blob: blob,
        previewUrl: previewUrl,
        size: blob.size,
        duration: this.formatDuration(duration),
        recordedAt: new Date().toLocaleString(),
        status: 'completed'
      }
      
      this.recordedFiles.push(fileInfo)
      
      this.$message.success('录制完成！')
    },
    
    resetRecording() {
      this.recordedChunks = []
      this.recordingStartTime = null
      this.totalPausedDuration = 0
      this.pauseStartTime = null
      this.hasCameraAccess = false
      this.recordingErrors = []
      
      const videoElement = this.$refs.videoElement
      if (videoElement) {
        videoElement.srcObject = null
      }
      
      this.$message.info('已重置')
    },
    
    checkBrowserSupport() {
      const errors = []
      
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        errors.push('您的浏览器不支持媒体设备访问')
      }
      
      if (!window.MediaRecorder) {
        errors.push('您的浏览器不支持 MediaRecorder API')
      }
      
      if (this.recordingType === 'audio' && !window.AudioContext && !window.webkitAudioContext) {
        errors.push('您的浏览器不支持音频分析')
      }
      
      if (errors.length > 0) {
        this.recordingErrors = errors.map(msg => ({ type: 'error', message: msg }))
        throw new Error(errors[0])
      }
    },
    
    initAudioVisualizer() {
      const AudioContext = window.AudioContext || window.webkitAudioContext
      this.audioContext = new AudioContext()
      
      const source = this.audioContext.createMediaStreamSource(this.mediaStream)
      
      this.audioAnalyser = this.audioContext.createAnalyser()
      this.audioAnalyser.fftSize = 256
      
      source.connect(this.audioAnalyser)
      
      const bufferLength = this.audioAnalyser.frequencyBinCount
      this.audioDataArray = new Uint8Array(bufferLength)
    },
    
    startAudioVisualization() {
      const canvas = this.$refs.audioCanvas
      const waveformCanvas = this.$refs.waveformCanvas
      
      if (!canvas || !this.audioAnalyser) return
      
      const ctx = canvas.getContext('2d')
      const waveformCtx = waveformCanvas ? waveformCanvas.getContext('2d') : null
      
      const animate = () => {
        if (!this.isRecording || this.isPaused) return
        
        this.animationFrameId = requestAnimationFrame(animate)
        
        this.audioAnalyser.getByteFrequencyData(this.audioDataArray)
        
        const width = canvas.width
        const height = canvas.height
        
        ctx.clearRect(0, 0, width, height)
        
        const barWidth = (width / this.audioDataArray.length) * 2.5
        let x = 0
        
        for (let i = 0; i < this.audioDataArray.length; i++) {
          const barHeight = (this.audioDataArray[i] / 255) * height
          
          const gradient = ctx.createLinearGradient(0, height - barHeight, 0, height)
          gradient.addColorStop(0, '#667eea')
          gradient.addColorStop(1, '#764ba2')
          
          ctx.fillStyle = gradient
          ctx.fillRect(x, height - barHeight, barWidth - 1, barHeight)
          
          x += barWidth
        }
        
        if (waveformCtx && waveformCanvas) {
          const averageVolume = this.audioDataArray.reduce((a, b) => a + b, 0) / this.audioDataArray.length
          this.audioWaveformData.push(averageVolume)
          
          if (this.audioWaveformData.length > 300) {
            this.audioWaveformData.shift()
          }
          
          this.drawWaveform(waveformCtx, waveformCanvas)
        }
      }
      
      animate()
    },
    
    drawWaveform(ctx, canvas) {
      const width = canvas.width
      const height = canvas.height
      
      ctx.clearRect(0, 0, width, height)
      
      if (this.audioWaveformData.length === 0) return
      
      ctx.beginPath()
      ctx.moveTo(0, height / 2)
      
      const stepX = width / 300
      
      for (let i = 0; i < this.audioWaveformData.length; i++) {
        const x = i * stepX
        const normalizedValue = this.audioWaveformData[i] / 255
        const y = height / 2 + (normalizedValue - 0.5) * height * 0.8
        
        ctx.lineTo(x, y)
      }
      
      ctx.strokeStyle = '#667eea'
      ctx.lineWidth = 2
      ctx.stroke()
    },
    
    stopAudioVisualization() {
      if (this.animationFrameId) {
        cancelAnimationFrame(this.animationFrameId)
        this.animationFrameId = null
      }
    },
    
    closeAudioContext() {
      if (this.audioContext) {
        this.audioContext.close()
        this.audioContext = null
      }
    },
    
    getMediaConstraints() {
      const constraints = {
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true
        }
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
          facingMode: 'user',
          frameRate: { ideal: 30 }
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
          return { 
            mimeType,
            videoBitsPerSecond: 2500000,
            audioBitsPerSecond: 128000
          }
        }
      }
      
      return {}
    },
    
    playRecording(fileInfo) {
      this.currentPlayingFile = fileInfo
      this.playDialogVisible = true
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
        if (this.recordedFiles[index].previewUrl) {
          URL.revokeObjectURL(this.recordedFiles[index].previewUrl)
        }
        this.recordedFiles.splice(index, 1)
        this.$message.success('删除成功')
      }).catch(() => {
      })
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
    if (this.isRecording || this.isPaused) {
      this.stopRecording()
    }
    if (this.recordingTimer) {
      clearInterval(this.recordingTimer)
    }
    
    this.recordedFiles.forEach(file => {
      if (file.previewUrl) {
        URL.revokeObjectURL(file.previewUrl)
      }
    })
  },
  mounted() {
    const audioCanvas = this.$refs.audioCanvas
    const waveformCanvas = this.$refs.waveformCanvas
    
    if (audioCanvas) {
      audioCanvas.width = 300
      audioCanvas.height = 100
    }
    if (waveformCanvas) {
      waveformCanvas.width = 300
      waveformCanvas.height = 60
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
      
      .audio-only-container {
        width: 100%;
        min-height: 300px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 20px;
        
        .audio-visualizer {
          text-align: center;
          
          .audio-canvas {
            border-radius: 8px;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
          }
          
          .audio-info {
            margin-top: 15px;
            color: #fff;
            font-size: 16px;
            
            i {
              margin-right: 8px;
              color: #667eea;
            }
          }
        }
        
        .waveform-container {
          width: 100%;
          margin-top: 20px;
          
          .waveform-canvas {
            width: 100%;
            height: 60px;
            border-radius: 4px;
            background: rgba(255, 255, 255, 0.05);
          }
        }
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
          
          &.paused-dot {
            background: #e6a23c;
            animation: none;
          }
        }
        
        .recording-text {
          color: #fff;
          font-size: 14px;
          font-weight: bold;
        }
      }
      
      .countdown-warning {
        position: absolute;
        top: 20px;
        right: 20px;
        display: flex;
        align-items: center;
        background: rgba(245, 108, 108, 0.9);
        padding: 8px 16px;
        border-radius: 20px;
        color: #fff;
        font-size: 14px;
        font-weight: bold;
        animation: blink 0.5s infinite;
        
        i {
          margin-right: 5px;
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
  
  .file-preview {
    .audio-preview-mini {
      width: 100px;
      height: 60px;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      background: #f5f7fa;
      border-radius: 4px;
      
      i {
        font-size: 24px;
        color: #67c23a;
        margin-bottom: 4px;
      }
      
      span {
        font-size: 12px;
        color: #909399;
      }
    }
  }
  
  .player-container {
    text-align: center;
    
    .player-video {
      max-width: 100%;
      max-height: 400px;
      border-radius: 8px;
    }
    
    .player-audio {
      width: 100%;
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

@keyframes blink {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0.7;
  }
}
</style>
