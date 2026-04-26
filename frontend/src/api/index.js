import axios from 'axios'
import { Message } from 'element-ui'

const service = axios.create({
  baseURL: process.env.VUE_APP_BASE_API || '/api',
  timeout: 300000,
  headers: {
    'Content-Type': 'application/json'
  }
})

service.interceptors.request.use(
  config => {
    return config
  },
  error => {
    console.error('Request error:', error)
    return Promise.reject(error)
  }
)

service.interceptors.response.use(
  response => {
    const res = response.data
    return res
  },
  error => {
    console.error('Response error:', error)
    Message({
      message: error.message || '请求失败',
      type: 'error',
      duration: 5000
    })
    return Promise.reject(error)
  }
)

export const uploadVideo = (file, onProgress) => {
  const formData = new FormData()
  formData.append('video', file)
  
  return service.post('/upload/video', formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    },
    onUploadProgress: progressEvent => {
      if (onProgress) {
        const percent = Math.round((progressEvent.loaded * 100) / progressEvent.total)
        onProgress(percent)
      }
    }
  })
}

export const uploadAudio = (file, onProgress) => {
  const formData = new FormData()
  formData.append('audio', file)
  
  return service.post('/upload/audio', formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    },
    onUploadProgress: progressEvent => {
      if (onProgress) {
        const percent = Math.round((progressEvent.loaded * 100) / progressEvent.total)
        onProgress(percent)
      }
    }
  })
}

export const uploadMultimodal = (videoFile, audioFile, onProgress) => {
  const formData = new FormData()
  if (videoFile) formData.append('video', videoFile)
  if (audioFile) formData.append('audio', audioFile)
  
  return service.post('/upload/multimodal', formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    },
    onUploadProgress: progressEvent => {
      if (onProgress) {
        const percent = Math.round((progressEvent.loaded * 100) / progressEvent.total)
        onProgress(percent)
      }
    }
  })
}

export const recognizeVideo = (videoPath, fileId) => {
  return service.post('/recognition/video', {
    video_path: videoPath,
    file_id: fileId
  })
}

export const recognizeAudio = (audioPath, fileId) => {
  return service.post('/recognition/audio', {
    audio_path: audioPath,
    file_id: fileId
  })
}

export const recognizeMultimodal = (data) => {
  return service.post('/recognition/multimodal', data)
}

export const uploadAndRecognize = (videoFile, audioFile, extractAudio = true) => {
  const formData = new FormData()
  if (videoFile) formData.append('video', videoFile)
  if (audioFile) formData.append('audio', audioFile)
  formData.append('extract_audio', extractAudio)
  
  return service.post('/recognition/upload-and-recognize', formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
}

export const uploadRecordingAudio = (blob) => {
  const formData = new FormData()
  formData.append('audio', blob, 'recording.webm')
  
  return service.post('/recording/audio-blob', formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
}

export const uploadRecordingVideo = (blob) => {
  const formData = new FormData()
  formData.append('video', blob, 'recording.webm')
  
  return service.post('/recording/video-blob', formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
}

export const checkHealth = () => {
  return service.get('/health')
}

export default service
