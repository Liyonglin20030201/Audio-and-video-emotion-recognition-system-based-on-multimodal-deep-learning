import Vue from 'vue'
import Vuex from 'vuex'

Vue.use(Vuex)

export default new Vuex.Store({
  state: {
    uploadedFiles: {
      video: null,
      audio: null
    },
    currentRecording: null,
    recognitionResults: [],
    historyRecords: [],
    isProcessing: false,
    currentResult: null
  },
  getters: {
    hasUploadedFiles: state => {
      return state.uploadedFiles.video !== null || state.uploadedFiles.audio !== null
    },
    getUploadedVideo: state => state.uploadedFiles.video,
    getUploadedAudio: state => state.uploadedFiles.audio,
    getHistoryRecords: state => state.historyRecords,
    getCurrentResult: state => state.currentResult,
    isProcessing: state => state.isProcessing
  },
  mutations: {
    SET_UPLOADED_VIDEO(state, file) {
      state.uploadedFiles.video = file
    },
    SET_UPLOADED_AUDIO(state, file) {
      state.uploadedFiles.audio = file
    },
    CLEAR_UPLOADED_FILES(state) {
      state.uploadedFiles = { video: null, audio: null }
    },
    SET_CURRENT_RECORDING(state, recording) {
      state.currentRecording = recording
    },
    ADD_RECOGNITION_RESULT(state, result) {
      state.recognitionResults.unshift(result)
      state.historyRecords.unshift({
        id: result.id || Date.now(),
        timestamp: new Date().toISOString(),
        ...result
      })
    },
    SET_CURRENT_RESULT(state, result) {
      state.currentResult = result
    },
    SET_PROCESSING(state, isProcessing) {
      state.isProcessing = isProcessing
    },
    CLEAR_HISTORY(state) {
      state.historyRecords = []
      state.recognitionResults = []
    }
  },
  actions: {
    uploadVideo({ commit }, file) {
      commit('SET_UPLOADED_VIDEO', file)
    },
    uploadAudio({ commit }, file) {
      commit('SET_UPLOADED_AUDIO', file)
    },
    clearUploads({ commit }) {
      commit('CLEAR_UPLOADED_FILES')
    },
    startRecording({ commit }, type) {
      commit('SET_CURRENT_RECORDING', {
        type,
        startTime: Date.now(),
        status: 'recording'
      })
    },
    stopRecording({ commit }) {
      commit('SET_CURRENT_RECORDING', null)
    },
    async processRecognition({ commit, state }, payload) {
      commit('SET_PROCESSING', true)
      
      try {
        const result = {
          id: Date.now(),
          timestamp: new Date().toISOString(),
          inputType: payload.type,
          success: true,
          emotion: {
            predicted_label: '中性',
            predicted_probability: 0.85,
            all_probabilities: {
              '中性': 0.85,
              '开心': 0.05,
              '悲伤': 0.03,
              '愤怒': 0.02,
              '恐惧': 0.02,
              '惊讶': 0.01,
              '厌恶': 0.01,
              '假笑': 0.0,
              '压抑': 0.01
            }
          },
          special_detections: {
            fake_smile: {
              is_fake_smile: false,
              fake_smile_confidence: 0.12,
              genuine_smile_confidence: 0.88,
              confidence: 0.88
            },
            suppressed_emotion: {
              is_suppressed: false,
              suppression_confidence: 0.08,
              suppressed_emotion: 0,
              suppressed_emotion_confidence: 0.92
            }
          }
        }
        
        commit('SET_CURRENT_RESULT', result)
        commit('ADD_RECOGNITION_RESULT', result)
        
        return result
      } catch (error) {
        throw error
      } finally {
        commit('SET_PROCESSING', false)
      }
    },
    clearHistory({ commit }) {
      commit('CLEAR_HISTORY')
    }
  },
  modules: {
  }
})
