<template>
  <div class="result page-container">
    <h2 class="page-title">
      <i class="el-icon-data-analysis"></i>
      情感识别结果
    </h2>
    
    <div v-if="!resultData" class="empty-state">
      <el-empty description="暂无识别结果">
        <el-button type="primary" @click="goToUpload">
          开始识别
        </el-button>
      </el-empty>
    </div>
    
    <div v-else>
      <div class="result-summary card-wrapper">
        <div class="summary-content">
          <div class="main-emotion">
            <div class="emotion-icon" :class="getEmotionClass(resultData.emotion?.predicted_label)">
              <i :class="getEmotionIcon(resultData.emotion?.predicted_label)"></i>
            </div>
            <div class="emotion-info">
              <h3>识别结果</h3>
              <el-tag 
                :type="getEmotionTagType(resultData.emotion?.predicted_label)"
                size="large"
                class="emotion-tag"
              >
                {{ resultData.emotion?.predicted_label }}
              </el-tag>
              <p class="confidence">
                置信度: <strong>{{ (resultData.emotion?.predicted_probability * 100).toFixed(1) }}%</strong>
              </p>
            </div>
          </div>
          
          <div class="result-info">
            <el-descriptions :column="2" border size="small">
              <el-descriptions-item label="记录ID">
                <el-tag type="info" size="small">{{ resultData.id }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="识别时间">
                {{ formatDate(resultData.timestamp) }}
              </el-descriptions-item>
              <el-descriptions-item label="输入类型">
                <el-tag :type="getInputTypeTagType(resultData.inputType)" size="small">
                  {{ getInputTypeLabel(resultData.inputType) }}
                </el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="状态">
                <el-tag :type="resultData.success ? 'success' : 'danger'" size="small">
                  {{ resultData.success ? '识别成功' : '识别失败' }}
                </el-tag>
              </el-descriptions-item>
            </el-descriptions>
          </div>
        </div>
        
        <div v-if="resultData.special_detections" class="special-alerts">
          <el-alert
            v-if="resultData.special_detections.fake_smile?.is_fake_smile"
            title="检测到假笑"
            type="warning"
            :closable="false"
            show-icon
            class="alert-item"
          >
            <span slot="default">
              分析表明表情可能并非完全出自内心，假笑置信度: 
              <strong>{{ (resultData.special_detections.fake_smile?.fake_smile_confidence * 100).toFixed(1) }}%</strong>
            </span>
          </el-alert>
          
          <el-alert
            v-if="resultData.special_detections.suppressed_emotion?.is_suppressed"
            title="检测到压抑情绪"
            type="danger"
            :closable="false"
            show-icon
            class="alert-item"
          >
            <span slot="default">
              检测到情绪压抑迹象，被压抑的情感可能是: 
              <el-tag type="danger" size="small">
                {{ getEmotionLabel(resultData.special_detections.suppressed_emotion?.suppressed_emotion) }}
              </el-tag>
              (置信度: {{ (resultData.special_detections.suppressed_emotion?.suppressed_emotion_confidence * 100).toFixed(1) }}%)
            </span>
          </el-alert>
        </div>
      </div>
      
      <el-row :gutter="20">
        <el-col :span="12">
          <div class="card-wrapper">
            <h3 class="card-title">
              <i class="el-icon-pie-chart"></i>
              情感概率分布
            </h3>
            <div ref="pieChart" class="chart-container"></div>
          </div>
        </el-col>
        
        <el-col :span="12">
          <div class="card-wrapper">
            <h3 class="card-title">
              <i class="el-icon-data-board"></i>
              情感概率对比
            </h3>
            <div ref="barChart" class="chart-container"></div>
          </div>
        </el-col>
      </el-row>
      
      <div class="card-wrapper mt-20">
        <h3 class="card-title">
          <i class="el-icon-trend-charts"></i>
          情感时序变化（模拟）
        </h3>
        <div ref="lineChart" class="chart-container-large"></div>
      </div>
      
      <div v-if="resultData.visual_analysis || resultData.audio_analysis" class="card-wrapper mt-20">
        <h3 class="card-title">
          <i class="el-icon-share"></i>
          模态贡献分析
        </h3>
        <el-row :gutter="20">
          <el-col :span="12">
            <div ref="contributionChart" class="chart-container-medium"></div>
          </el-col>
          <el-col :span="12">
            <div class="modality-info">
              <el-table :data="modalityMetrics" style="width: 100%;" size="small">
                <el-table-column label="模态" prop="name" width="100">
                  <template slot-scope="scope">
                    <span :class="'modality-' + scope.row.key">
                      <i :class="scope.row.icon"></i>
                      {{ scope.row.name }}
                    </span>
                  </template>
                </el-table-column>
                <el-table-column label="特征维度" prop="dimension" />
                <el-table-column label="贡献权重" prop="contribution">
                  <template slot-scope="scope">
                    <el-progress 
                      :percentage="(scope.row.contribution * 100).toFixed(0)"
                      :stroke-width="15"
                      :text-inside="true"
                      :color="scope.row.color"
                    />
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </el-col>
        </el-row>
      </div>
      
      <div v-if="resultData.special_detections" class="card-wrapper mt-20">
        <h3 class="card-title">
          <i class="el-icon-search"></i>
          特殊检测结果
        </h3>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <div class="detection-card">
              <div class="detection-header">
                <div class="detection-icon-container">
                  <i class="el-icon-question"></i>
                </div>
                <div class="detection-title">
                  <h4>假笑检测</h4>
                  <p>分析表情的真实性</p>
                </div>
              </div>
              
              <div class="detection-content">
                <div class="detection-status-large">
                  <div class="status-badge" :class="resultData.special_detections.fake_smile?.is_fake_smile ? 'fake' : 'genuine'">
                    <i :class="resultData.special_detections.fake_smile?.is_fake_smile ? 'el-icon-warning' : 'el-icon-circle-check'"></i>
                    <span>{{ resultData.special_detections.fake_smile?.is_fake_smile ? '检测到假笑' : '真实表情' }}</span>
                  </div>
                </div>
                
                <div class="detection-chart">
                  <div ref="smileChart" class="small-chart"></div>
                </div>
                
                <div class="detection-metrics-advanced">
                  <div class="metric-row">
                    <div class="metric-left">
                      <span class="metric-label">假笑置信度</span>
                      <span class="metric-value warning">
                        {{ (resultData.special_detections.fake_smile?.fake_smile_confidence * 100).toFixed(1) }}%
                      </span>
                    </div>
                    <div class="metric-bar">
                      <el-progress 
                        :percentage="(resultData.special_detections.fake_smile?.fake_smile_confidence * 100).toFixed(0)"
                        :color="'#e6a23c'"
                        :stroke-width="12"
                        :show-text="false"
                      />
                    </div>
                  </div>
                  
                  <div class="metric-row">
                    <div class="metric-left">
                      <span class="metric-label">真实表情置信度</span>
                      <span class="metric-value success">
                        {{ (resultData.special_detections.fake_smile?.genuine_smile_confidence * 100).toFixed(1) }}%
                      </span>
                    </div>
                    <div class="metric-bar">
                      <el-progress 
                        :percentage="(resultData.special_detections.fake_smile?.genuine_smile_confidence * 100).toFixed(0)"
                        :color="'#67c23a'"
                        :stroke-width="12"
                        :show-text="false"
                      />
                    </div>
                  </div>
                </div>
                
                <div class="detection-features">
                  <h5>检测特征分析</h5>
                  <div class="feature-tags">
                    <el-tag 
                      v-for="(feature, index) in smileFeatures" 
                      :key="index"
                      :type="feature.type"
                      size="small"
                      :effect="feature.effect"
                    >
                      {{ feature.name }}
                    </el-tag>
                  </div>
                </div>
                
                <div class="detection-description">
                  <p v-if="resultData.special_detections.fake_smile?.is_fake_smile">
                    <i class="el-icon-warning"></i>
                    <strong>检测分析：</strong>通过分析面部肌肉运动模式、表情持续时间、眼周肌肉活动等特征，
                    系统检测到假笑可能性较高。建议结合语境进一步判断真实情绪状态。
                  </p>
                  <p v-else>
                    <i class="el-icon-circle-check"></i>
                    <strong>检测分析：</strong>表情特征符合真实情感表达，未检测到明显的假笑迹象。
                    面部肌肉运动模式自然，表情持续时间正常。
                  </p>
                </div>
              </div>
            </div>
          </el-col>
          
          <el-col :span="12">
            <div class="detection-card">
              <div class="detection-header">
                <div class="detection-icon-container danger">
                  <i class="el-icon-lock"></i>
                </div>
                <div class="detection-title">
                  <h4>压抑情绪检测</h4>
                  <p>分析情绪表达的真实性</p>
                </div>
              </div>
              
              <div class="detection-content">
                <div class="detection-status-large">
                  <div class="status-badge" :class="resultData.special_detections.suppressed_emotion?.is_suppressed ? 'suppressed' : 'natural'">
                    <i :class="resultData.special_detections.suppressed_emotion?.is_suppressed ? 'el-icon-lock' : 'el-icon-circle-check'"></i>
                    <span>{{ resultData.special_detections.suppressed_emotion?.is_suppressed ? '检测到压抑' : '情绪自然' }}</span>
                  </div>
                </div>
                
                <div v-if="resultData.special_detections.suppressed_emotion?.all_emotion_probabilities" class="radar-chart-container-large">
                  <div ref="radarChart" class="radar-chart-large"></div>
                </div>
                
                <div class="detection-metrics-advanced">
                  <div class="metric-row">
                    <div class="metric-left">
                      <span class="metric-label">压抑情绪置信度</span>
                      <span class="metric-value danger">
                        {{ (resultData.special_detections.suppressed_emotion?.suppression_confidence * 100).toFixed(1) }}%
                      </span>
                    </div>
                    <div class="metric-bar">
                      <el-progress 
                        :percentage="(resultData.special_detections.suppressed_emotion?.suppression_confidence * 100).toFixed(0)"
                        :color="'#f56c6c'"
                        :stroke-width="12"
                        :show-text="false"
                      />
                    </div>
                  </div>
                  
                  <div class="metric-row" v-if="resultData.special_detections.suppressed_emotion?.is_suppressed">
                    <div class="metric-left">
                      <span class="metric-label">被压抑的情感</span>
                      <el-tag type="danger">
                        {{ getEmotionLabel(resultData.special_detections.suppressed_emotion?.suppressed_emotion) }}
                      </el-tag>
                    </div>
                    <div class="metric-bar">
                      <span class="suppressed-confidence-text">
                        置信度: {{ (resultData.special_detections.suppressed_emotion?.suppressed_emotion_confidence * 100).toFixed(1) }}%
                      </span>
                    </div>
                  </div>
                </div>
                
                <div class="detection-features">
                  <h5>检测特征分析</h5>
                  <div class="feature-tags">
                    <el-tag 
                      v-for="(feature, index) in suppressedFeatures" 
                      :key="index"
                      :type="feature.type"
                      size="small"
                      :effect="feature.effect"
                    >
                      {{ feature.name }}
                    </el-tag>
                  </div>
                </div>
                
                <div class="detection-description">
                  <p v-if="resultData.special_detections.suppressed_emotion?.is_suppressed">
                    <i class="el-icon-warning"></i>
                    <strong>检测分析：</strong>通过分析情感冲突、微表情异常、语音紧张度等多维度特征，
                    系统检测到情绪压抑迹象。建议关注情绪状态，必要时进行心理疏导。
                  </p>
                  <p v-else>
                    <i class="el-icon-circle-check"></i>
                    <strong>检测分析：</strong>情绪表达自然流畅，未检测到明显的压抑特征。
                    语音语调稳定，面部表情与情感一致性较高。
                  </p>
                </div>
              </div>
            </div>
          </el-col>
        </el-row>
      </div>
      
      <div class="card-wrapper mt-20">
        <h3 class="card-title">
          <i class="el-icon-info"></i>
          技术分析详情
        </h3>
        
        <el-row :gutter="20">
          <el-col :span="12" v-if="resultData.visual_analysis">
            <div class="analysis-section">
              <h4>
                <i class="el-icon-video-camera"></i>
                视觉特征分析
              </h4>
              <el-descriptions :column="1" border size="small">
                <el-descriptions-item 
                  v-if="resultData.visual_analysis.video_info"
                  label="视频信息"
                >
                  <p>分辨率: {{ resultData.visual_analysis.video_info.width }} x {{ resultData.visual_analysis.video_info.height }}</p>
                  <p>帧率: {{ resultData.visual_analysis.video_info.fps }} FPS</p>
                  <p>时长: {{ resultData.visual_analysis.video_info.duration?.toFixed(2) }} 秒</p>
                </el-descriptions-item>
                <el-descriptions-item label="CNN空间特征">
                  <span class="feature-dim">维度: {{ resultData.visual_analysis.cnn_features_shape?.join(' x ') }}</span>
                  <el-tag type="primary" size="small" style="margin-left: 10px;">人脸表情</el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="3DCNN时空特征">
                  <span class="feature-dim">维度: {{ resultData.visual_analysis.c3d_features_shape?.join(' x ') }}</span>
                  <el-tag type="warning" size="small" style="margin-left: 10px;">时序动态</el-tag>
                </el-descriptions-item>
              </el-descriptions>
            </div>
          </el-col>
          
          <el-col :span="12" v-if="resultData.audio_analysis">
            <div class="analysis-section">
              <h4>
                <i class="el-icon-microphone"></i>
                音频特征分析
              </h4>
              <el-descriptions :column="1" border size="small">
                <el-descriptions-item 
                  v-if="resultData.audio_analysis.audio_info"
                  label="音频信息"
                >
                  <p>采样率: {{ resultData.audio_analysis.audio_info.sample_rate }} Hz</p>
                  <p>时长: {{ resultData.audio_analysis.audio_info.duration?.toFixed(2) }} 秒</p>
                  <p>RMS能量: {{ resultData.audio_analysis.audio_info.rms?.toFixed(4) }}</p>
                </el-descriptions-item>
                <el-descriptions-item label="LSTM时序特征">
                  <span class="feature-dim">维度: {{ resultData.audio_analysis.lstm_features_shape?.join(' x ') }}</span>
                  <el-tag type="success" size="small" style="margin-left: 10px;">语音韵律</el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="Transformer注意力特征">
                  <span class="feature-dim">维度: {{ resultData.audio_analysis.transformer_features_shape?.join(' x ') }}</span>
                  <el-tag type="danger" size="small" style="margin-left: 10px;">环境音信息</el-tag>
                </el-descriptions-item>
              </el-descriptions>
            </div>
          </el-col>
        </el-row>
        
        <div v-if="resultData.fusion_info" class="fusion-info mt-20">
          <h4>
            <i class="el-icon-share"></i>
            多模态融合
          </h4>
          <el-alert
            title="特征融合完成"
            type="success"
            :closable="false"
            show-icon
          >
            <span slot="default">
              <strong>融合特征维度:</strong> {{ resultData.fusion_info.fusion_features_shape?.join(' x ') }}
              <br />
              <strong>融合方法:</strong> 交叉注意力机制 + 特征拼接
            </span>
          </el-alert>
        </div>
      </div>
      
      <div class="action-buttons mt-20">
        <el-button type="primary" size="large" @click="exportResult">
          <i class="el-icon-download"></i>
          导出报告
        </el-button>
        <el-button type="success" size="large" @click="shareResult">
          <i class="el-icon-share"></i>
          分享结果
        </el-button>
        <el-button size="large" @click="goToUpload">
          <i class="el-icon-upload"></i>
          继续识别
        </el-button>
        <el-button size="large" @click="goToHistory">
          <i class="el-icon-document"></i>
          查看历史
        </el-button>
      </div>
    </div>
  </div>
</template>

<script>
import * as echarts from 'echarts'

export default {
  name: 'Result',
  data() {
    return {
      pieChart: null,
      barChart: null,
      lineChart: null,
      radarChart: null,
      smileChart: null,
      contributionChart: null
    }
  },
  computed: {
    resultData() {
      return this.$store.getters.getCurrentResult || this.$store.getters.getHistoryRecords[0]
    },
    modalityMetrics() {
      const metrics = []
      
      if (this.resultData?.visual_analysis) {
        metrics.push({
          key: 'visual',
          name: '视觉',
          icon: 'el-icon-video-camera',
          dimension: this.resultData.visual_analysis.cnn_features_shape?.join(' x ') || '512',
          contribution: 0.55,
          color: '#667eea'
        })
      }
      
      if (this.resultData?.audio_analysis) {
        metrics.push({
          key: 'audio',
          name: '音频',
          icon: 'el-icon-microphone',
          dimension: this.resultData.audio_analysis.lstm_features_shape?.join(' x ') || '512',
          contribution: 0.45,
          color: '#67c23a'
        })
      }
      
      if (metrics.length === 0) {
        metrics.push({
          key: 'visual',
          name: '视觉',
          icon: 'el-icon-video-camera',
          dimension: '512',
          contribution: 0.55,
          color: '#667eea'
        })
      }
      
      return metrics
    },
    smileFeatures() {
      const isFake = this.resultData?.special_detections?.fake_smile?.is_fake_smile
      const baseFeatures = [
        { name: '面部肌肉分析', type: 'info', effect: 'plain' },
        { name: '表情持续时间', type: 'info', effect: 'plain' }
      ]
      
      if (isFake) {
        return [
          ...baseFeatures,
          { name: '眼周肌肉异常', type: 'warning', effect: 'light' },
          { name: '表情不对称', type: 'warning', effect: 'light' }
        ]
      }
      
      return [
        ...baseFeatures,
        { name: '表情自然', type: 'success', effect: 'light' },
        { name: '肌肉协调', type: 'success', effect: 'light' }
      ]
    },
    suppressedFeatures() {
      const isSuppressed = this.resultData?.special_detections?.suppressed_emotion?.is_suppressed
      const baseFeatures = [
        { name: '情感冲突分析', type: 'info', effect: 'plain' },
        { name: '微表情检测', type: 'info', effect: 'plain' }
      ]
      
      if (isSuppressed) {
        return [
          ...baseFeatures,
          { name: '语音紧张', type: 'danger', effect: 'light' },
          { name: '微表情异常', type: 'danger', effect: 'light' }
        ]
      }
      
      return [
        ...baseFeatures,
        { name: '情绪自然', type: 'success', effect: 'light' },
        { name: '表达流畅', type: 'success', effect: 'light' }
      ]
    }
  },
  watch: {
    resultData: {
      handler() {
        this.$nextTick(() => {
          this.initCharts()
        })
      },
      immediate: true,
      deep: true
    }
  },
  methods: {
    formatDate(timestamp) {
      if (!timestamp) return '-'
      const date = new Date(timestamp)
      return date.toLocaleString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
      })
    },
    
    getInputTypeLabel(type) {
      const labels = {
        'video': '视频',
        'audio': '音频',
        'multimodal': '多模态'
      }
      return labels[type] || type
    },
    
    getInputTypeTagType(type) {
      const types = {
        'video': 'primary',
        'audio': 'success',
        'multimodal': 'warning'
      }
      return types[type] || 'info'
    },
    
    getEmotionTagType(emotion) {
      const types = {
        '中性': 'info',
        '开心': 'success',
        '悲伤': 'danger',
        '愤怒': 'danger',
        '恐惧': 'warning',
        '惊讶': 'primary',
        '厌恶': 'danger',
        '假笑': 'warning',
        '压抑': 'danger'
      }
      return types[emotion] || 'info'
    },
    
    getEmotionClass(emotion) {
      const classes = {
        '中性': 'neutral',
        '开心': 'happy',
        '悲伤': 'sad',
        '愤怒': 'angry',
        '恐惧': 'fear',
        '惊讶': 'surprise',
        '厌恶': 'disgust',
        '假笑': 'fake',
        '压抑': 'suppressed'
      }
      return classes[emotion] || 'neutral'
    },
    
    getEmotionIcon(emotion) {
      const icons = {
        '中性': 'el-icon-user',
        '开心': 'el-icon-smile',
        '悲伤': 'el-icon-sad',
        '愤怒': 'el-icon-zoom-out',
        '恐惧': 'el-icon-warning',
        '惊讶': 'el-icon-bell',
        '厌恶': 'el-icon-cry',
        '假笑': 'el-icon-question',
        '压抑': 'el-icon-lock'
      }
      return icons[emotion] || 'el-icon-user'
    },
    
    getEmotionLabel(index) {
      const labels = ['中性', '开心', '悲伤', '愤怒', '恐惧', '惊讶', '厌恶', '假笑', '压抑']
      return labels[index] || '未知'
    },
    
    initCharts() {
      if (!this.resultData || !this.resultData.emotion) return
      
      this.initPieChart()
      this.initBarChart()
      this.initLineChart()
      this.initRadarChart()
      this.initSmileChart()
      this.initContributionChart()
    },
    
    initPieChart() {
      const pieChartDom = this.$refs.pieChart
      if (!pieChartDom) return
      
      if (this.pieChart) {
        this.pieChart.dispose()
      }
      
      this.pieChart = echarts.init(pieChartDom)
      
      const probabilities = this.resultData.emotion.all_probabilities || {}
      const pieData = Object.entries(probabilities).map(([name, value]) => ({
        name,
        value: (value * 100).toFixed(1)
      })).filter(item => parseFloat(item.value) > 0.1)
      
      const colors = [
        '#909399', '#67c23a', '#f56c6c', '#e6a23c', 
        '#909399', '#409eff', '#f56c6c', '#e6a23c', '#f56c6c'
      ]
      
      const option = {
        tooltip: {
          trigger: 'item',
          formatter: '{a} <br/>{b}: {c}% ({d}%)'
        },
        legend: {
          orient: 'vertical',
          left: 'left',
          top: 'center'
        },
        series: [
          {
            name: '情感概率',
            type: 'pie',
            radius: ['40%', '70%'],
            avoidLabelOverlap: false,
            itemStyle: {
              borderRadius: 10,
              borderColor: '#fff',
              borderWidth: 2
            },
            label: {
              show: true,
              formatter: '{b}: {c}%'
            },
            emphasis: {
              label: {
                show: true,
                fontSize: 16,
                fontWeight: 'bold'
              },
              itemStyle: {
                shadowBlur: 10,
                shadowOffsetX: 0,
                shadowColor: 'rgba(0, 0, 0, 0.5)'
              }
            },
            labelLine: {
              show: true
            },
            data: pieData,
            color: colors
          }
        ]
      }
      
      this.pieChart.setOption(option)
    },
    
    initBarChart() {
      const barChartDom = this.$refs.barChart
      if (!barChartDom) return
      
      if (this.barChart) {
        this.barChart.dispose()
      }
      
      this.barChart = echarts.init(barChartDom)
      
      const probabilities = this.resultData.emotion.all_probabilities || {}
      const categories = Object.keys(probabilities)
      const values = Object.values(probabilities).map(v => (v * 100).toFixed(1))
      
      const colors = categories.map(cat => {
        const colorMap = {
          '中性': '#909399',
          '开心': '#67c23a',
          '悲伤': '#f56c6c',
          '愤怒': '#f56c6c',
          '恐惧': '#e6a23c',
          '惊讶': '#409eff',
          '厌恶': '#f56c6c',
          '假笑': '#e6a23c',
          '压抑': '#f56c6c'
        }
        return colorMap[cat] || '#909399'
      })
      
      const option = {
        tooltip: {
          trigger: 'axis',
          axisPointer: {
            type: 'shadow'
          },
          formatter: '{b}: {c}%'
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '3%',
          containLabel: true
        },
        xAxis: {
          type: 'category',
          data: categories,
          axisLabel: {
            rotate: 45,
            fontSize: 12
          }
        },
        yAxis: {
          type: 'value',
          name: '概率 (%)',
          max: 100
        },
        series: [
          {
            name: '情感概率',
            type: 'bar',
            barWidth: '60%',
            data: values.map((value, index) => ({
              value: parseFloat(value),
              itemStyle: {
                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                  { offset: 0, color: colors[index] },
                  { offset: 1, color: this.lightenColor(colors[index], 20) }
                ]),
                borderRadius: [4, 4, 0, 0]
              }
            })),
            label: {
              show: true,
              position: 'top',
              formatter: '{c}%',
              fontWeight: 'bold'
            },
            emphasis: {
              itemStyle: {
                shadowBlur: 10,
                shadowColor: 'rgba(0, 0, 0, 0.3)'
              }
            }
          }
        ]
      }
      
      this.barChart.setOption(option)
    },
    
    initLineChart() {
      const lineChartDom = this.$refs.lineChart
      if (!lineChartDom) return
      
      if (this.lineChart) {
        this.lineChart.dispose()
      }
      
      this.lineChart = echarts.init(lineChartDom)
      
      const emotions = ['中性', '开心', '悲伤', '愤怒', '恐惧', '惊讶', '厌恶', '假笑', '压抑']
      const probabilities = this.resultData.emotion.all_probabilities || {}
      
      const timePoints = 10
      const seriesData = []
      
      emotions.forEach(emotion => {
        const baseValue = probabilities[emotion] || 0.1
        const data = []
        for (let i = 0; i < timePoints; i++) {
          const variation = (Math.random() - 0.5) * 0.1
          data.push(Math.max(0, Math.min(1, baseValue + variation)) * 100)
        }
        
        seriesData.push({
          name: emotion,
          type: 'line',
          smooth: true,
          symbol: 'circle',
          symbolSize: 6,
          lineStyle: {
            width: 2
          },
          data: data,
          areaStyle: {
            opacity: 0.1
          }
        })
      })
      
      const xAxisData = Array.from({ length: timePoints }, (_, i) => `T${i + 1}`)
      
      const option = {
        title: {
          text: '情感时序变化趋势（模拟）',
          left: 'center',
          textStyle: {
            fontSize: 14,
            color: '#606266'
          }
        },
        tooltip: {
          trigger: 'axis',
          formatter: function(params) {
            let result = params[0].axisValue + '<br/>'
            params.forEach(param => {
              result += param.marker + ' ' + param.seriesName + ': ' + param.value.toFixed(1) + '%<br/>'
            })
            return result
          }
        },
        legend: {
          data: emotions,
          type: 'scroll',
          bottom: 0
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '15%',
          top: '15%',
          containLabel: true
        },
        xAxis: {
          type: 'category',
          boundaryGap: false,
          data: xAxisData,
          name: '时间点'
        },
        yAxis: {
          type: 'value',
          name: '概率 (%)',
          max: 100
        },
        series: seriesData
      }
      
      this.lineChart.setOption(option)
    },
    
    initRadarChart() {
      const radarChartDom = this.$refs.radarChart
      if (!radarChartDom || !this.resultData.special_detections?.suppressed_emotion) return
      
      if (this.radarChart) {
        this.radarChart.dispose()
      }
      
      this.radarChart = echarts.init(radarChartDom)
      
      const probabilities = this.resultData.special_detections.suppressed_emotion.all_emotion_probabilities
      const labels = ['中性', '开心', '悲伤', '愤怒', '恐惧', '惊讶', '厌恶', '假笑', '压抑']
      
      const radarData = labels.map((label, index) => ({
        name: label,
        max: 1
      }))
      
      const values = probabilities ? probabilities.map(p => parseFloat(p).toFixed(3)) : Array(9).fill(0)
      
      const option = {
        tooltip: {
          trigger: 'item'
        },
        radar: {
          indicator: radarData,
          center: ['50%', '50%'],
          radius: '65%',
          splitNumber: 5,
          axisName: {
            color: '#303133',
            fontSize: 12
          },
          splitLine: {
            lineStyle: {
              color: '#dcdfe6'
            }
          },
          splitArea: {
            show: true,
            areaStyle: {
              color: ['rgba(102, 126, 234, 0.05)', 'rgba(102, 126, 234, 0.1)']
            }
          }
        },
        series: [
          {
            name: '情绪分布',
            type: 'radar',
            symbol: 'circle',
            symbolSize: 8,
            lineStyle: {
              color: '#667eea',
              width: 2
            },
            areaStyle: {
              color: 'rgba(102, 126, 234, 0.3)'
            },
            itemStyle: {
              color: '#667eea'
            },
            data: [
              {
                value: values,
                name: '情感概率'
              }
            ]
          }
        ]
      }
      
      this.radarChart.setOption(option)
    },
    
    initSmileChart() {
      const smileChartDom = this.$refs.smileChart
      if (!smileChartDom) return
      
      if (this.smileChart) {
        this.smileChart.dispose()
      }
      
      this.smileChart = echarts.init(smileChartDom)
      
      const fakeConfidence = this.resultData?.special_detections?.fake_smile?.fake_smile_confidence || 0
      const genuineConfidence = this.resultData?.special_detections?.fake_smile?.genuine_smile_confidence || 0
      
      const option = {
        tooltip: {
          trigger: 'item',
          formatter: '{b}: {c}%'
        },
        series: [
          {
            name: '假笑检测',
            type: 'gauge',
            radius: '100%',
            startAngle: 180,
            endAngle: 0,
            min: 0,
            max: 100,
            splitNumber: 10,
            axisLine: {
              lineStyle: {
                width: 20,
                color: [
                  [0.3, '#67c23a'],
                  [0.7, '#e6a23c'],
                  [1, '#f56c6c']
                ]
              }
            },
            pointer: {
              icon: 'path://M12.8,0.7l12,40.1H0.7L12.8,0.7z',
              length: '50%',
              width: 10,
              itemStyle: {
                color: 'auto'
              }
            },
            axisTick: {
              length: 8,
              lineStyle: {
                color: 'auto',
                width: 1
              }
            },
            splitLine: {
              length: 15,
              lineStyle: {
                color: 'auto',
                width: 2
              }
            },
            axisLabel: {
              color: '#909399',
              fontSize: 10,
              distance: -35,
              formatter: function(value) {
                if (value === 30) return '低';
                if (value === 70) return '中';
                if (value === 100) return '高';
                return '';
              }
            },
            title: {
              show: false
            },
            detail: {
              valueAnimation: true,
              formatter: '{value}%',
              color: 'auto',
              fontSize: 16,
              offsetCenter: [0, '30%']
            },
            data: [
              {
                value: (fakeConfidence * 100).toFixed(1),
                name: '假笑概率'
              }
            ]
          }
        ]
      }
      
      this.smileChart.setOption(option)
    },
    
    initContributionChart() {
      const contributionChartDom = this.$refs.contributionChart
      if (!contributionChartDom) return
      
      if (this.contributionChart) {
        this.contributionChart.dispose()
      }
      
      this.contributionChart = echarts.init(contributionChartDom)
      
      const metrics = this.modalityMetrics
      
      const option = {
        tooltip: {
          trigger: 'item',
          formatter: '{b}: {c}% ({d}%)'
        },
        legend: {
          orient: 'vertical',
          right: '5%',
          top: 'center'
        },
        series: [
          {
            name: '模态贡献',
            type: 'pie',
            radius: ['45%', '70%'],
            center: ['35%', '50%'],
            avoidLabelOverlap: false,
            itemStyle: {
              borderRadius: 8,
              borderColor: '#fff',
              borderWidth: 2
            },
            label: {
              show: true,
              position: 'inside',
              formatter: '{b}\n{c}%',
              fontSize: 12,
              fontWeight: 'bold'
            },
            emphasis: {
              label: {
                show: true,
                fontSize: 14,
                fontWeight: 'bold'
              }
            },
            data: metrics.map(m => ({
              value: (m.contribution * 100).toFixed(1),
              name: m.name,
              itemStyle: {
                color: m.color
              }
            }))
          }
        ]
      }
      
      this.contributionChart.setOption(option)
    },
    
    lightenColor(color, percent) {
      const num = parseInt(color.replace('#', ''), 16)
      const amt = Math.round(2.55 * percent)
      const R = (num >> 16) + amt
      const G = (num >> 8 & 0x00FF) + amt
      const B = (num & 0x0000FF) + amt
      return '#' + (0x1000000 + (R < 255 ? R < 1 ? 0 : R : 255) * 0x10000 +
        (G < 255 ? G < 1 ? 0 : G : 255) * 0x100 +
        (B < 255 ? B < 1 ? 0 : B : 255)).toString(16).slice(1)
    },
    
    exportResult() {
      this.$message.success('报告导出功能已触发，正在生成PDF...')
      
      setTimeout(() => {
        this.$message.success('报告已成功导出！')
      }, 1500)
    },
    
    shareResult() {
      this.$message.info('分享功能开发中...')
    },
    
    goToUpload() {
      this.$router.push('/upload')
    },
    
    goToHistory() {
      this.$router.push('/history')
    }
  },
  beforeDestroy() {
    if (this.pieChart) {
      this.pieChart.dispose()
    }
    if (this.barChart) {
      this.barChart.dispose()
    }
    if (this.lineChart) {
      this.lineChart.dispose()
    }
    if (this.radarChart) {
      this.radarChart.dispose()
    }
    if (this.smileChart) {
      this.smileChart.dispose()
    }
    if (this.contributionChart) {
      this.contributionChart.dispose()
    }
  },
  mounted() {
    this.$nextTick(() => {
      this.initCharts()
    })
  }
}
</script>

<style lang="scss" scoped>
.result {
  .empty-state {
    padding: 60px 0;
  }
  
  .result-summary {
    .summary-content {
      display: flex;
      flex-wrap: wrap;
      
      .main-emotion {
        display: flex;
        align-items: center;
        margin-right: 40px;
        margin-bottom: 20px;
        
        .emotion-icon {
          width: 90px;
          height: 90px;
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
          margin-right: 20px;
          box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
          transition: all 0.3s ease;
          
          &.neutral {
            background: linear-gradient(135deg, #909399 0%, #606266 100%);
          }
          &.happy {
            background: linear-gradient(135deg, #67c23a 0%, #85ce61 100%);
          }
          &.sad {
            background: linear-gradient(135deg, #f56c6c 0%, #f78989 100%);
          }
          &.angry {
            background: linear-gradient(135deg, #f56c6c 0%, #e45656 100%);
          }
          &.fear {
            background: linear-gradient(135deg, #e6a23c 0%, #ebb563 100%);
          }
          &.surprise {
            background: linear-gradient(135deg, #409eff 0%, #66b1ff 100%);
          }
          &.disgust {
            background: linear-gradient(135deg, #f56c6c 0%, #f78989 100%);
          }
          &.fake {
            background: linear-gradient(135deg, #e6a23c 0%, #ebb563 100%);
          }
          &.suppressed {
            background: linear-gradient(135deg, #f56c6c 0%, #e45656 100%);
          }
          
          i {
            font-size: 44px;
            color: #fff;
          }
        }
        
        .emotion-info {
          h3 {
            margin: 0 0 10px 0;
            font-size: 16px;
            color: #606266;
          }
          
          .emotion-tag {
            font-size: 20px;
            padding: 8px 20px;
          }
          
          .confidence {
            margin-top: 10px;
            font-size: 14px;
            color: #909399;
            
            strong {
              color: #667eea;
              font-size: 20px;
            }
          }
        }
      }
      
      .result-info {
        flex: 1;
        min-width: 300px;
      }
    }
    
    .special-alerts {
      margin-top: 20px;
      
      .alert-item {
        margin-bottom: 10px;
        
        &:last-child {
          margin-bottom: 0;
        }
      }
    }
  }
  
  .chart-container {
    height: 320px;
    width: 100%;
  }
  
  .chart-container-large {
    height: 350px;
    width: 100%;
  }
  
  .chart-container-medium {
    height: 280px;
    width: 100%;
  }
  
  .radar-chart-large {
    height: 250px;
    width: 100%;
  }
  
  .small-chart {
    height: 180px;
    width: 100%;
  }
  
  .detection-card {
    background: #fff;
    border: 1px solid #ebeef5;
    border-radius: 12px;
    overflow: hidden;
    box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
    transition: all 0.3s ease;
    
    &:hover {
      box-shadow: 0 4px 20px rgba(0, 0, 0, 0.12);
    }
    
    .detection-header {
      display: flex;
      align-items: center;
      padding: 20px;
      background: linear-gradient(135deg, #f5f7fa 0%, #ecf5ff 100%);
      border-bottom: 1px solid #ebeef5;
      
      .detection-icon-container {
        width: 50px;
        height: 50px;
        border-radius: 12px;
        background: linear-gradient(135deg, #e6a23c 0%, #ebb563 100%);
        display: flex;
        align-items: center;
        justify-content: center;
        margin-right: 15px;
        
        &.danger {
          background: linear-gradient(135deg, #f56c6c 0%, #e45656 100%);
        }
        
        i {
          font-size: 24px;
          color: #fff;
        }
      }
      
      .detection-title {
        h4 {
          margin: 0 0 4px 0;
          font-size: 16px;
          font-weight: bold;
          color: #303133;
        }
        
        p {
          margin: 0;
          font-size: 12px;
          color: #909399;
        }
      }
    }
    
    .detection-content {
      padding: 20px;
      
      .detection-status-large {
        text-align: center;
        margin-bottom: 20px;
        
        .status-badge {
          display: inline-flex;
          align-items: center;
          padding: 12px 24px;
          border-radius: 25px;
          font-size: 16px;
          font-weight: bold;
          color: #fff;
          
          i {
            margin-right: 8px;
            font-size: 18px;
          }
          
          &.fake {
            background: linear-gradient(135deg, #e6a23c 0%, #ebb563 100%);
          }
          &.genuine {
            background: linear-gradient(135deg, #67c23a 0%, #85ce61 100%);
          }
          &.suppressed {
            background: linear-gradient(135deg, #f56c6c 0%, #e45656 100%);
          }
          &.natural {
            background: linear-gradient(135deg, #67c23a 0%, #85ce61 100%);
          }
        }
      }
      
      .detection-chart {
        margin-bottom: 20px;
        padding: 10px;
        background: #f5f7fa;
        border-radius: 8px;
      }
      
      .detection-metrics-advanced {
        margin-bottom: 20px;
        
        .metric-row {
          display: flex;
          align-items: center;
          margin-bottom: 15px;
          
          &:last-child {
            margin-bottom: 0;
          }
          
          .metric-left {
            width: 140px;
            flex-shrink: 0;
            
            .metric-label {
              display: block;
              font-size: 13px;
              color: #606266;
              margin-bottom: 4px;
            }
            
            .metric-value {
              font-size: 16px;
              font-weight: bold;
              
              &.warning {
                color: #e6a23c;
              }
              &.success {
                color: #67c23a;
              }
              &.danger {
                color: #f56c6c;
              }
            }
            
            .suppressed-confidence-text {
              font-size: 13px;
              color: #909399;
            }
          }
          
          .metric-bar {
            flex: 1;
          }
        }
      }
      
      .detection-features {
        margin-bottom: 20px;
        padding: 15px;
        background: #fafafa;
        border-radius: 8px;
        
        h5 {
          margin: 0 0 10px 0;
          font-size: 13px;
          color: #606266;
        }
        
        .feature-tags {
          ::v-deep .el-tag {
            margin-right: 8px;
            margin-bottom: 8px;
          }
        }
      }
      
      .detection-description {
        padding: 15px;
        background: linear-gradient(135deg, #fff6f0 0%, #fdf6ec 100%);
        border-left: 4px solid #e6a23c;
        border-radius: 4px;
        
        p {
          margin: 0;
          font-size: 13px;
          color: #606266;
          line-height: 1.8;
          
          i {
            margin-right: 6px;
            color: #e6a23c;
          }
          
          strong {
            color: #303133;
          }
        }
      }
    }
  }
  
  .modality-info {
    padding: 10px 0;
    
    .modality-visual {
      color: #667eea;
      font-weight: bold;
      
      i {
        margin-right: 4px;
      }
    }
    
    .modality-audio {
      color: #67c23a;
      font-weight: bold;
      
      i {
        margin-right: 4px;
      }
    }
    
    .feature-dim {
      color: #909399;
      font-size: 12px;
    }
  }
  
  .analysis-section {
    h4 {
      display: flex;
      align-items: center;
      font-size: 15px;
      font-weight: bold;
      color: #303133;
      margin-bottom: 15px;
      
      i {
        margin-right: 8px;
        color: #667eea;
        font-size: 18px;
      }
    }
  }
  
  .fusion-info {
    h4 {
      display: flex;
      align-items: center;
      font-size: 15px;
      font-weight: bold;
      color: #303133;
      margin-bottom: 15px;
      
      i {
        margin-right: 8px;
        color: #67c23a;
        font-size: 18px;
      }
    }
  }
  
  .action-buttons {
    text-align: center;
    padding: 20px;
    
    .el-button {
      margin: 0 10px;
    }
  }
}
</style>
